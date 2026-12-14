"""Manufacturing MRP, Shop-Floor Execution & Action Center Service (M07 — Workflow D)."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.responses import AppError
from app.modules.inventory.models import StockBalance
from app.modules.inventory.service import InventoryLedgerService, ZERO, q4
from app.modules.manufacturing.models import BillOfMaterial, BomLine, ProductionException, ProductionOrder


@dataclass
class MrpRequirement:
    component_product_id: int
    required_qty: Decimal
    available_qty: Decimal
    shortage_qty: Decimal


def calculate_mrp_requirements(
    bom_lines: List[Dict],
    bom_output_qty: Decimal,
    planned_qty: Decimal,
    available_by_product: Dict[int, Decimal],
) -> List[MrpRequirement]:
    """Pure MRP explosion including scrap allowance."""
    scale = Decimal(planned_qty) / Decimal(bom_output_qty)
    reqs: List[MrpRequirement] = []
    for line in bom_lines:
        comp_id = int(line["component_product_id"])
        base_req = Decimal(line["qty_required"]) * scale
        scrap_mult = Decimal("1") + (Decimal(line.get("scrap_pct", 0)) / Decimal("100"))
        req = q4(base_req * scrap_mult)
        avail = q4(available_by_product.get(comp_id, ZERO))
        shortage = max(ZERO, q4(req - avail))
        reqs.append(MrpRequirement(component_product_id=comp_id, required_qty=req, available_qty=avail, shortage_qty=shortage))
    return reqs


def calculate_yield_pct(produced_qty: Decimal, scrap_qty: Decimal) -> Decimal:
    total = Decimal(produced_qty) + Decimal(scrap_qty)
    if total <= ZERO:
        return Decimal("0.00")
    return ((Decimal(produced_qty) / total) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class ManufacturingService:
    @classmethod
    def release_order_and_consume(cls, db: Session, tenant_id: int, company_id: int, order_id: int, actor_user_id: int, request=None) -> ProductionOrder:
        po = db.scalar(select(ProductionOrder).where(ProductionOrder.id == order_id, ProductionOrder.company_id == company_id))
        if not po or po.status not in ("PLANNED", "MATERIAL_BLOCKED"):
            raise AppError("PROD_INVALID_STATE", "Only PLANNED or MATERIAL_BLOCKED orders can be released.", status_code=409)

        bom = db.scalar(select(BillOfMaterial).where(BillOfMaterial.id == po.bom_id))
        lines = list(db.scalars(select(BomLine).where(BomLine.bom_id == bom.id)))

        avail_map: Dict[int, Decimal] = {}
        for l in lines:
            bal = db.scalar(
                select(StockBalance).where(
                    StockBalance.company_id == company_id,
                    StockBalance.warehouse_id == po.warehouse_id,
                    StockBalance.product_id == l.component_product_id,
                )
            )
            avail_map[l.component_product_id] = q4(bal.qty_on_hand - bal.qty_reserved) if bal else ZERO

        reqs = calculate_mrp_requirements(
            [{"component_product_id": l.component_product_id, "qty_required": l.qty_required, "scrap_pct": l.scrap_pct} for l in lines],
            bom.output_qty,
            po.planned_qty,
            avail_map,
        )
        shortages = [r for r in reqs if r.shortage_qty > ZERO]
        if shortages:
            po.status = "MATERIAL_BLOCKED"
            db.add(
                ProductionException(
                    tenant_id=tenant_id,
                    company_id=company_id,
                    production_order_id=po.id,
                    severity="HIGH",
                    category="MATERIAL_SHORTAGE",
                    title=f"Order {po.order_number} blocked by {len(shortages)} component shortage(s).",
                    owner_user_id=actor_user_id,
                    status="OPEN",
                )
            )
            db.flush()
            return po

        for r in reqs:
            InventoryLedgerService.record_movement(
                db=db,
                tenant_id=tenant_id,
                company_id=company_id,
                warehouse_id=po.warehouse_id,
                product_id=r.component_product_id,
                movement_type="PROD_CONSUME",
                qty_change=-r.required_qty,
                source_doc_type="PRODUCTION_ORDER",
                source_doc_id=po.id,
                actor_user_id=actor_user_id,
                request=request,
            )

        po.status = "IN_PROGRESS"
        return po

    @classmethod
    def complete_order_and_receive_fg(
        cls,
        db: Session,
        tenant_id: int,
        company_id: int,
        order_id: int,
        produced_qty: Decimal,
        scrap_qty: Decimal,
        unit_cost: Decimal,
        actor_user_id: int,
        request=None,
    ) -> ProductionOrder:
        po = db.scalar(select(ProductionOrder).where(ProductionOrder.id == order_id, ProductionOrder.company_id == company_id))
        if not po or po.status not in ("IN_PROGRESS", "QC_PENDING"):
            raise AppError("PROD_INVALID_STATE", "Only IN_PROGRESS or QC_PENDING orders can be completed.", status_code=409)
        bom = db.scalar(select(BillOfMaterial).where(BillOfMaterial.id == po.bom_id))

        InventoryLedgerService.record_movement(
            db=db,
            tenant_id=tenant_id,
            company_id=company_id,
            warehouse_id=po.warehouse_id,
            product_id=bom.finished_product_id,
            movement_type="PROD_RECEIPT",
            qty_change=q4(Decimal(produced_qty)),
            unit_cost=q4(Decimal(unit_cost)),
            source_doc_type="PRODUCTION_ORDER",
            source_doc_id=po.id,
            actor_user_id=actor_user_id,
            request=request,
        )
        po.produced_qty = q4(Decimal(produced_qty))
        po.scrap_qty = q4(Decimal(scrap_qty))
        po.status = "COMPLETED"
        return po
