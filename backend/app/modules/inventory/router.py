from decimal import Decimal
from typing import Any, Optional
from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.database import get_tenant_db
from app.core.deps import AuthenticatedTenantUser, require_permission
from app.core.responses import AppError, paginated_response, success_response
from app.modules.inventory.models import (
    Product,
    ProductCategory,
    StockBalance,
    StockLedgerEntry,
    StockTransfer,
    UnitOfMeasurement,
    Warehouse,
)
from app.modules.inventory.service import InventoryLedgerService, ZERO, q4

router = APIRouter(prefix="/inventory", tags=["M04 - Inventory & Warehouse"])


class UomCreate(BaseModel):
    code: str = Field(..., min_length=1, max_length=20)
    name: str = Field(..., min_length=2, max_length=80)


class ProductCreate(BaseModel):
    sku: str = Field(..., min_length=2, max_length=80)
    name: str = Field(..., min_length=2, max_length=220)
    product_type: str = Field(default="GOODS", pattern="^(GOODS|SERVICE)$")
    uom_id: int
    hsn_sac_code: Optional[str] = None
    brand: Optional[str] = None
    track_batch: bool = False
    track_serial: bool = False
    purchase_cost: Decimal = ZERO
    selling_price: Decimal = ZERO
    reorder_level: Decimal = ZERO


class WarehouseCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=180)
    is_default: bool = False
    address_json: Optional[Any] = None


class StockAdjustmentReq(BaseModel):
    warehouse_id: int
    product_id: int
    qty_change: Decimal
    unit_cost: Optional[Decimal] = None


class StockTransferCreate(BaseModel):
    source_warehouse_id: int
    dest_warehouse_id: int
    product_id: int
    qty: Decimal = Field(..., gt=0)


@router.get("/uoms")
def list_uoms(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("inventory:product:read")),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(UnitOfMeasurement).order_by(UnitOfMeasurement.code.asc())))
    return success_response([{"id": u.id, "code": u.code, "name": u.name} for u in rows], request)


@router.post("/uoms")
def create_uom(
    body: UomCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("inventory:product:write")),
    db: Session = Depends(get_tenant_db),
):
    u = UnitOfMeasurement(tenant_id=auth.tenant.id, code=body.code.upper(), name=body.name)
    db.add(u)
    db.commit()
    return success_response({"id": u.id, "code": u.code, "name": u.name}, request, status_code=201)


@router.get("/products")
def list_products(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    auth: AuthenticatedTenantUser = Depends(require_permission("inventory:product:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    stmt = select(Product).where(Product.company_id == auth.company_id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = list(db.scalars(stmt.order_by(Product.id.desc()).offset((page - 1) * page_size).limit(page_size)))
    return paginated_response(
        [
            {
                "id": p.id,
                "sku": p.sku,
                "name": p.name,
                "product_type": p.product_type,
                "hsn_sac_code": p.hsn_sac_code,
                "brand": p.brand,
                "purchase_cost": f"{p.purchase_cost:.4f}",
                "selling_price": f"{p.selling_price:.4f}",
                "reorder_level": f"{p.reorder_level:.4f}",
                "track_batch": p.track_batch,
                "track_serial": p.track_serial,
                "is_active": p.is_active,
            }
            for p in rows
        ],
        page,
        page_size,
        total,
        request,
    )


@router.post("/products")
def create_product(
    body: ProductCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("inventory:product:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    dup = db.scalar(select(Product).where(Product.company_id == auth.company_id, Product.sku == body.sku.upper()))
    if dup:
        raise AppError("PRODUCT_DUPLICATE_SKU", "Product SKU already exists in this company.", status_code=409)
    p = Product(tenant_id=auth.tenant.id, company_id=auth.company_id, **{**body.model_dump(), "sku": body.sku.upper()})
    db.add(p)
    db.commit()
    return success_response({"id": p.id, "sku": p.sku, "name": p.name}, request, status_code=201)


@router.get("/warehouses")
def list_warehouses(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("inventory:warehouse:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(Warehouse).where(Warehouse.company_id == auth.company_id).order_by(Warehouse.code.asc())))
    return success_response(
        [{"id": w.id, "code": w.code, "name": w.name, "is_default": w.is_default, "is_active": w.is_active} for w in rows],
        request,
    )


@router.post("/warehouses")
def create_warehouse(
    body: WarehouseCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("inventory:warehouse:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    dup = db.scalar(select(Warehouse).where(Warehouse.company_id == auth.company_id, Warehouse.code == body.code.upper()))
    if dup:
        raise AppError("WAREHOUSE_DUPLICATE_CODE", "Warehouse code already exists.", status_code=409)
    w = Warehouse(tenant_id=auth.tenant.id, company_id=auth.company_id, **{**body.model_dump(), "code": body.code.upper()})
    db.add(w)
    db.commit()
    return success_response({"id": w.id, "code": w.code, "name": w.name}, request, status_code=201)


@router.get("/stock-balances")
def list_stock_balances(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("inventory:stock:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = db.execute(
        select(
            StockBalance.id,
            StockBalance.warehouse_id,
            Warehouse.code.label("wh_code"),
            StockBalance.product_id,
            Product.sku,
            Product.name.label("product_name"),
            Product.reorder_level,
            StockBalance.qty_on_hand,
            StockBalance.qty_reserved,
            StockBalance.avg_unit_cost,
        )
        .join(Warehouse, Warehouse.id == StockBalance.warehouse_id)
        .join(Product, Product.id == StockBalance.product_id)
        .where(StockBalance.company_id == auth.company_id)
        .order_by(Product.sku.asc())
    ).all()
    return success_response(
        [
            {
                "id": r.id,
                "warehouse_code": r.wh_code,
                "sku": r.sku,
                "product_name": r.product_name,
                "qty_on_hand": f"{r.qty_on_hand:.4f}",
                "qty_reserved": f"{r.qty_reserved:.4f}",
                "qty_available": f"{q4(r.qty_on_hand - r.qty_reserved):.4f}",
                "avg_unit_cost": f"{r.avg_unit_cost:.4f}",
                "valuation": f"{q4(r.qty_on_hand * r.avg_unit_cost):.4f}",
                "low_stock": r.qty_on_hand <= r.reorder_level,
            }
            for r in rows
        ],
        request,
    )


@router.post("/stock-adjustments")
def create_stock_adjustment(
    body: StockAdjustmentReq,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("inventory:stock:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    sle = InventoryLedgerService.record_movement(
        db=db,
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        warehouse_id=body.warehouse_id,
        product_id=body.product_id,
        movement_type="ADJUSTMENT",
        qty_change=body.qty_change,
        unit_cost=body.unit_cost,
        source_doc_type="MANUAL_ADJUSTMENT",
        source_doc_id=0,
        actor_user_id=auth.user.id,
        request=request,
    )
    db.commit()
    return success_response(
        {"ledger_id": sle.id, "qty_change": f"{sle.qty_change:.4f}", "running_qty": f"{sle.running_qty:.4f}"},
        request,
        status_code=201,
    )


@router.get("/stock-ledger")
def list_stock_ledger(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    auth: AuthenticatedTenantUser = Depends(require_permission("inventory:stock:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    stmt = select(StockLedgerEntry).where(StockLedgerEntry.company_id == auth.company_id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = list(db.scalars(stmt.order_by(StockLedgerEntry.id.desc()).offset((page - 1) * page_size).limit(page_size)))
    return paginated_response(
        [
            {
                "id": s.id,
                "warehouse_id": s.warehouse_id,
                "product_id": s.product_id,
                "movement_type": s.movement_type,
                "source_doc_type": s.source_doc_type,
                "qty_change": f"{s.qty_change:.4f}",
                "unit_cost": f"{s.unit_cost:.4f}",
                "value_change": f"{s.value_change:.4f}",
                "running_qty": f"{s.running_qty:.4f}",
                "posting_time": s.posting_time.isoformat(),
            }
            for s in rows
        ],
        page,
        page_size,
        total,
        request,
    )


@router.post("/transfers")
def create_stock_transfer(
    body: StockTransferCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("inventory:stock:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    if body.source_warehouse_id == body.dest_warehouse_id:
        raise AppError("TRANSFER_SAME_WAREHOUSE", "Source and destination warehouses must differ.", status_code=422)
    cnt = db.scalar(select(func.count(StockTransfer.id)).where(StockTransfer.company_id == auth.company_id)) or 0
    tr = StockTransfer(
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        transfer_number=f"TRF-{cnt + 1:06d}",
        source_warehouse_id=body.source_warehouse_id,
        dest_warehouse_id=body.dest_warehouse_id,
        product_id=body.product_id,
        qty=body.qty,
        status="DRAFT",
    )
    db.add(tr)
    db.commit()
    return success_response({"id": tr.id, "transfer_number": tr.transfer_number, "status": tr.status}, request, status_code=201)


@router.post("/transfers/{transfer_id}/dispatch")
def dispatch_transfer(
    transfer_id: int,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("inventory:stock:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    tr = InventoryLedgerService.dispatch_transfer(db, auth.tenant.id, auth.company_id, transfer_id, auth.user.id, request)
    db.commit()
    return success_response({"id": tr.id, "status": tr.status}, request)


@router.post("/transfers/{transfer_id}/receive")
def receive_transfer(
    transfer_id: int,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("inventory:stock:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    tr = InventoryLedgerService.receive_transfer(db, auth.tenant.id, auth.company_id, transfer_id, auth.user.id, request)
    db.commit()
    return success_response({"id": tr.id, "status": tr.status}, request)


@router.get("/dashboard")
def inventory_dashboard(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("inventory:stock:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    total_products = db.scalar(select(func.count(Product.id)).where(Product.company_id == auth.company_id)) or 0
    total_warehouses = db.scalar(select(func.count(Warehouse.id)).where(Warehouse.company_id == auth.company_id)) or 0
    bals = list(db.scalars(select(StockBalance).where(StockBalance.company_id == auth.company_id)))
    total_val = sum((q4(b.qty_on_hand * b.avg_unit_cost) for b in bals), ZERO)
    low_stock_count = db.scalar(
        select(func.count(StockBalance.id))
        .join(Product, Product.id == StockBalance.product_id)
        .where(StockBalance.company_id == auth.company_id, StockBalance.qty_on_hand <= Product.reorder_level)
    ) or 0
    return success_response(
        {
            "total_products": total_products,
            "total_warehouses": total_warehouses,
            "inventory_valuation": f"{total_val:.4f}",
            "low_stock_items": low_stock_count,
        },
        request,
    )


@router.get("/mrp-shortages")
def mrp_shortage_analysis(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("inventory:stock:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    """Explode open production order BOMs against warehouse stock balances to compute real MRP shortages."""
    from app.modules.manufacturing.models import BillOfMaterial, BomLine, ProductionOrder

    open_orders = list(
        db.scalars(
            select(ProductionOrder).where(
                ProductionOrder.company_id == auth.company_id,
                ProductionOrder.status.in_(["PLANNED", "MATERIAL_BLOCKED", "IN_PROGRESS"]),
            )
        )
    )
    demand_map: dict[int, dict] = {}
    for order in open_orders:
        bom = db.scalar(select(BillOfMaterial).where(BillOfMaterial.id == order.bom_id))
        if not bom:
            continue
        lines = list(db.scalars(select(BomLine).where(BomLine.bom_id == bom.id)))
        ratio = q4(order.planned_qty / bom.output_qty) if bom.output_qty > ZERO else order.planned_qty
        for line in lines:
            req_qty = q4(line.qty_required * ratio * (Decimal("1") + line.scrap_pct / Decimal("100")))
            entry = demand_map.setdefault(
                line.component_product_id,
                {"demanded_qty": ZERO, "source_orders": []},
            )
            entry["demanded_qty"] = q4(entry["demanded_qty"] + req_qty)
            entry["source_orders"].append(order.order_number)

    # Also include low-stock items at or below reorder level even if no open production order exists
    low_bals = db.execute(
        select(
            Product.id,
            Product.sku,
            Product.name,
            Product.reorder_level,
            func.coalesce(func.sum(StockBalance.qty_on_hand - StockBalance.qty_reserved), 0).label("avail"),
        )
        .outerjoin(
            StockBalance,
            (StockBalance.product_id == Product.id) & (StockBalance.company_id == auth.company_id),
        )
        .where(Product.company_id == auth.company_id)
        .group_by(Product.id, Product.sku, Product.name, Product.reorder_level)
    ).all()

    results = []
    for r in low_bals:
        avail = q4(Decimal(str(r.avail)))
        demanded = demand_map.get(r.id, {}).get("demanded_qty", ZERO)
        reorder = q4(r.reorder_level)
        effective_need = max(demanded, reorder) if (demanded > ZERO or avail <= reorder) else ZERO
        if effective_need == ZERO:
            continue
        shortage = q4(max(effective_need - avail, ZERO))
        wh_rows = db.execute(
            select(Warehouse.name, StockBalance.qty_on_hand)
            .join(Warehouse, Warehouse.id == StockBalance.warehouse_id)
            .where(StockBalance.company_id == auth.company_id, StockBalance.product_id == r.id)
        ).all()
        results.append(
            {
                "product_id": r.id,
                "sku": r.sku,
                "product_name": r.name,
                "demanded_qty": f"{demanded:.4f}",
                "reorder_level": f"{reorder:.4f}",
                "available_qty": f"{avail:.4f}",
                "shortage_qty": f"{shortage:.4f}",
                "status": "SHORTAGE" if shortage > ZERO else "SUFFICIENT",
                "source_refs": demand_map.get(r.id, {}).get("source_orders", ["Reorder Policy"]),
                "warehouse_stock": [f"{w.name}: {w.qty_on_hand:.2f}" for w in wh_rows],
            }
        )
    results.sort(key=lambda x: Decimal(x["shortage_qty"]), reverse=True)
    return success_response(results, request)
