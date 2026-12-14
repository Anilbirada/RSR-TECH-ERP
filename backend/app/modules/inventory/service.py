"""Atomic Inventory Ledger & Valuation Service (M04)."""
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.audit import log_tenant_audit
from app.core.responses import AppError
from app.modules.inventory.models import StockBalance, StockLedgerEntry, StockReservation, StockTransfer
from app.modules.organisation.models import Company

ZERO = Decimal("0.0000")
Q4 = Decimal("0.0001")


def q4(val: Decimal) -> Decimal:
    return val.quantize(Q4, rounding=ROUND_HALF_UP)


def calculate_weighted_avg_cost(
    existing_qty: Decimal,
    existing_avg_cost: Decimal,
    incoming_qty: Decimal,
    incoming_unit_cost: Decimal,
) -> Decimal:
    """Pure weighted-average unit cost calculation for stock receipts."""
    if incoming_qty <= ZERO:
        return q4(existing_avg_cost)
    if existing_qty <= ZERO:
        return q4(incoming_unit_cost)
    total_val = (existing_qty * existing_avg_cost) + (incoming_qty * incoming_unit_cost)
    total_qty = existing_qty + incoming_qty
    return q4(total_val / total_qty)


def check_stock_availability(
    qty_on_hand: Decimal,
    qty_reserved: Decimal,
    requested_issue_qty: Decimal,
    allow_negative_stock: bool,
) -> None:
    """Enforces company negative-stock policy."""
    if requested_issue_qty <= ZERO:
        raise AppError("INVENTORY_INVALID_QTY", "Issue quantity must be strictly positive.", status_code=422)
    available = q4(qty_on_hand - qty_reserved)
    if not allow_negative_stock and available < requested_issue_qty:
        raise AppError(
            "INSUFFICIENT_STOCK",
            f"Insufficient available stock: available={available:.4f}, requested={requested_issue_qty:.4f}.",
            status_code=422,
        )


class InventoryLedgerService:
    """Authoritative service for all stock movements across Sales, Procurement, Manufacturing & Transfers."""

    @staticmethod
    def _get_or_create_balance_for_update(
        db: Session,
        tenant_id: int,
        company_id: int,
        warehouse_id: int,
        product_id: int,
        variant_id: int = 0,
        batch_id: int = 0,
    ) -> StockBalance:
        bal = db.scalar(
            select(StockBalance)
            .where(
                StockBalance.company_id == company_id,
                StockBalance.warehouse_id == warehouse_id,
                StockBalance.product_id == product_id,
                StockBalance.variant_id == variant_id,
                StockBalance.batch_id == batch_id,
            )
            .with_for_update()
        )
        if not bal:
            bal = StockBalance(
                tenant_id=tenant_id,
                company_id=company_id,
                warehouse_id=warehouse_id,
                product_id=product_id,
                variant_id=variant_id,
                batch_id=batch_id,
                qty_on_hand=ZERO,
                qty_reserved=ZERO,
                avg_unit_cost=ZERO,
            )
            db.add(bal)
            db.flush()
        return bal

    @classmethod
    def record_movement(
        cls,
        db: Session,
        tenant_id: int,
        company_id: int,
        warehouse_id: int,
        product_id: int,
        movement_type: str,
        qty_change: Decimal,
        source_doc_type: str,
        source_doc_id: int,
        unit_cost: Optional[Decimal] = None,
        variant_id: int = 0,
        batch_id: int = 0,
        journal_entry_id: Optional[int] = None,
        actor_user_id: Optional[int] = None,
        request=None,
    ) -> StockLedgerEntry:
        qty_delta = q4(Decimal(qty_change))
        if qty_delta == ZERO:
            raise AppError("INVENTORY_ZERO_MOVEMENT", "Stock movement quantity cannot be zero.", status_code=422)

        company = db.scalar(select(Company).where(Company.id == company_id))
        allow_neg = bool(company.allow_negative_stock) if company else False

        bal = cls._get_or_create_balance_for_update(
            db, tenant_id, company_id, warehouse_id, product_id, variant_id, batch_id
        )

        if qty_delta < ZERO:
            check_stock_availability(bal.qty_on_hand, bal.qty_reserved, abs(qty_delta), allow_neg)
            effective_cost = q4(bal.avg_unit_cost if unit_cost is None else Decimal(unit_cost))
            new_qty = q4(bal.qty_on_hand + qty_delta)
        else:
            effective_cost = q4(Decimal(unit_cost) if unit_cost is not None else bal.avg_unit_cost)
            bal.avg_unit_cost = calculate_weighted_avg_cost(bal.qty_on_hand, bal.avg_unit_cost, qty_delta, effective_cost)
            new_qty = q4(bal.qty_on_hand + qty_delta)

        bal.qty_on_hand = new_qty
        val_change = q4(qty_delta * effective_cost)

        sle = StockLedgerEntry(
            tenant_id=tenant_id,
            company_id=company_id,
            warehouse_id=warehouse_id,
            product_id=product_id,
            variant_id=variant_id or None,
            batch_id=batch_id or None,
            movement_type=movement_type,
            source_doc_type=source_doc_type,
            source_doc_id=source_doc_id,
            qty_change=qty_delta,
            unit_cost=effective_cost,
            value_change=val_change,
            running_qty=new_qty,
            journal_entry_id=journal_entry_id,
        )
        db.add(sle)
        db.flush()

        log_tenant_audit(
            db,
            tenant_id=tenant_id,
            company_id=company_id,
            module_name="inventory",
            entity_type="stock_ledger_entry",
            entity_id=sle.id,
            action=movement_type,
            actor_user_id=actor_user_id,
            after_json={"product_id": product_id, "warehouse_id": warehouse_id, "qty_change": f"{qty_delta:.4f}", "running_qty": f"{new_qty:.4f}"},
            request=request,
        )
        return sle

    @classmethod
    def reserve_stock(
        cls,
        db: Session,
        tenant_id: int,
        company_id: int,
        warehouse_id: int,
        product_id: int,
        qty: Decimal,
        source_doc_type: str,
        source_doc_id: int,
    ) -> StockReservation:
        req_qty = q4(Decimal(qty))
        company = db.scalar(select(Company).where(Company.id == company_id))
        allow_neg = bool(company.allow_negative_stock) if company else False
        bal = cls._get_or_create_balance_for_update(db, tenant_id, company_id, warehouse_id, product_id)
        check_stock_availability(bal.qty_on_hand, bal.qty_reserved, req_qty, allow_neg)
        bal.qty_reserved = q4(bal.qty_reserved + req_qty)
        res = StockReservation(
            tenant_id=tenant_id,
            company_id=company_id,
            warehouse_id=warehouse_id,
            product_id=product_id,
            source_doc_type=source_doc_type,
            source_doc_id=source_doc_id,
            qty_reserved=req_qty,
            status="ACTIVE",
        )
        db.add(res)
        db.flush()
        return res

    @classmethod
    def dispatch_transfer(cls, db: Session, tenant_id: int, company_id: int, transfer_id: int, actor_user_id: int, request=None) -> StockTransfer:
        tr = db.scalar(select(StockTransfer).where(StockTransfer.id == transfer_id, StockTransfer.company_id == company_id))
        if not tr or tr.status != "DRAFT":
            raise AppError("TRANSFER_INVALID_STATE", "Only DRAFT transfers can be dispatched.", status_code=409)
        cls.record_movement(
            db=db,
            tenant_id=tenant_id,
            company_id=company_id,
            warehouse_id=tr.source_warehouse_id,
            product_id=tr.product_id,
            movement_type="TRANSFER_OUT",
            qty_change=-tr.qty,
            source_doc_type="STOCK_TRANSFER",
            source_doc_id=tr.id,
            actor_user_id=actor_user_id,
            request=request,
        )
        tr.status = "DISPATCHED"
        return tr

    @classmethod
    def receive_transfer(cls, db: Session, tenant_id: int, company_id: int, transfer_id: int, actor_user_id: int, request=None) -> StockTransfer:
        tr = db.scalar(select(StockTransfer).where(StockTransfer.id == transfer_id, StockTransfer.company_id == company_id))
        if not tr or tr.status != "DISPATCHED":
            raise AppError("TRANSFER_INVALID_STATE", "Only DISPATCHED transfers can be received.", status_code=409)
        src_bal = db.scalar(
            select(StockBalance).where(
                StockBalance.company_id == company_id,
                StockBalance.warehouse_id == tr.source_warehouse_id,
                StockBalance.product_id == tr.product_id,
            )
        )
        unit_cost = src_bal.avg_unit_cost if src_bal else ZERO
        cls.record_movement(
            db=db,
            tenant_id=tenant_id,
            company_id=company_id,
            warehouse_id=tr.dest_warehouse_id,
            product_id=tr.product_id,
            movement_type="TRANSFER_IN",
            qty_change=tr.qty,
            unit_cost=unit_cost,
            source_doc_type="STOCK_TRANSFER",
            source_doc_id=tr.id,
            actor_user_id=actor_user_id,
            request=request,
        )
        tr.status = "RECEIVED"
        return tr
