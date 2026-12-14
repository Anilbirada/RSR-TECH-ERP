from datetime import date
from decimal import Decimal
from typing import List
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.database import get_tenant_db, utcnow
from app.core.deps import AuthenticatedTenantUser, require_permission
from app.core.responses import AppError, success_response
from app.modules.inventory.service import ZERO
from app.modules.manufacturing.models import BillOfMaterial, BomLine, ProductionException, ProductionOrder, WorkCentre
from app.modules.manufacturing.service import ManufacturingService, calculate_yield_pct

router = APIRouter(prefix="/manufacturing", tags=["M07 - Manufacturing & Production"])


class WorkCentreCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=160)
    hourly_cost_rate: Decimal = ZERO
    capacity_per_day: Decimal = Decimal("8.00")


class BomLineReq(BaseModel):
    component_product_id: int
    qty_required: Decimal = Field(..., gt=0)
    scrap_pct: Decimal = Decimal("0.00")


class BomCreate(BaseModel):
    bom_code: str = Field(..., min_length=2, max_length=60)
    finished_product_id: int
    output_qty: Decimal = Decimal("1.0000")
    lines: List[BomLineReq]


class ProductionOrderCreate(BaseModel):
    bom_id: int
    warehouse_id: int
    planned_qty: Decimal = Field(..., gt=0)
    planned_start: date
    planned_end: date


class CompleteOrderReq(BaseModel):
    produced_qty: Decimal = Field(..., gt=0)
    scrap_qty: Decimal = ZERO
    unit_cost: Decimal = ZERO


@router.get("/work-centres")
def list_work_centres(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("mfg:order:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(WorkCentre).where(WorkCentre.company_id == auth.company_id)))
    return success_response(
        [{"id": w.id, "code": w.code, "name": w.name, "hourly_cost_rate": f"{w.hourly_cost_rate:.4f}", "capacity_per_day": f"{w.capacity_per_day:.2f}"} for w in rows],
        request,
    )


@router.post("/work-centres")
def create_work_centre(
    body: WorkCentreCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("mfg:order:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    wc = WorkCentre(tenant_id=auth.tenant.id, company_id=auth.company_id, **{**body.model_dump(), "code": body.code.upper()})
    db.add(wc)
    db.commit()
    return success_response({"id": wc.id, "code": wc.code}, request, status_code=201)


@router.get("/boms")
def list_boms(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("mfg:order:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(BillOfMaterial).where(BillOfMaterial.company_id == auth.company_id)))
    return success_response(
        [{"id": b.id, "bom_code": b.bom_code, "finished_product_id": b.finished_product_id, "output_qty": f"{b.output_qty:.4f}"} for b in rows],
        request,
    )


@router.post("/boms")
def create_bom(
    body: BomCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("mfg:order:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    bom = BillOfMaterial(
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        bom_code=body.bom_code.upper(),
        finished_product_id=body.finished_product_id,
        output_qty=body.output_qty,
    )
    db.add(bom)
    db.flush()
    for l in body.lines:
        db.add(BomLine(tenant_id=auth.tenant.id, bom_id=bom.id, **l.model_dump()))
    db.commit()
    return success_response({"id": bom.id, "bom_code": bom.bom_code}, request, status_code=201)


@router.get("/orders")
def list_production_orders(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("mfg:order:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(ProductionOrder).where(ProductionOrder.company_id == auth.company_id).order_by(ProductionOrder.id.desc())))
    return success_response(
        [
            {
                "id": o.id,
                "order_number": o.order_number,
                "bom_id": o.bom_id,
                "planned_qty": f"{o.planned_qty:.4f}",
                "produced_qty": f"{o.produced_qty:.4f}",
                "scrap_qty": f"{o.scrap_qty:.4f}",
                "planned_end": o.planned_end.isoformat(),
                "status": o.status,
            }
            for o in rows
        ],
        request,
    )


@router.post("/orders")
def create_production_order(
    body: ProductionOrderCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("mfg:order:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    cnt = db.scalar(select(func.count(ProductionOrder.id)).where(ProductionOrder.company_id == auth.company_id)) or 0
    po = ProductionOrder(
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        order_number=f"MO-{body.planned_start.year}-{cnt + 1:06d}",
        status="PLANNED",
        **body.model_dump(),
    )
    db.add(po)
    db.commit()
    return success_response({"id": po.id, "order_number": po.order_number, "status": po.status}, request, status_code=201)


@router.post("/orders/{order_id}/release")
def release_production_order(
    order_id: int,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("mfg:order:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    po = ManufacturingService.release_order_and_consume(db, auth.tenant.id, auth.company_id, order_id, auth.user.id, request)
    db.commit()
    return success_response({"id": po.id, "order_number": po.order_number, "status": po.status}, request)


@router.post("/orders/{order_id}/complete")
def complete_production_order(
    order_id: int,
    body: CompleteOrderReq,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("mfg:order:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    po = ManufacturingService.complete_order_and_receive_fg(
        db, auth.tenant.id, auth.company_id, order_id, body.produced_qty, body.scrap_qty, body.unit_cost, auth.user.id, request
    )
    db.commit()
    return success_response({"id": po.id, "status": po.status, "yield_pct": f"{calculate_yield_pct(po.produced_qty, po.scrap_qty):.2f}"}, request)


@router.get("/exceptions")
def list_exceptions(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("mfg:order:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(ProductionException).where(ProductionException.company_id == auth.company_id).order_by(ProductionException.id.desc())))
    return success_response(
        [{"id": e.id, "severity": e.severity, "category": e.category, "title": e.title, "status": e.status} for e in rows],
        request,
    )


@router.post("/exceptions/{exc_id}/resolve")
def resolve_exception(
    exc_id: int,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("mfg:order:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    exc = db.scalar(select(ProductionException).where(ProductionException.id == exc_id, ProductionException.company_id == auth.company_id))
    if not exc:
        raise AppError("EXCEPTION_NOT_FOUND", "Action Center exception not found.", status_code=404)
    exc.status = "RESOLVED"
    exc.resolved_at = utcnow()
    db.commit()
    return success_response({"id": exc.id, "status": exc.status}, request)


@router.get("/dashboard")
def production_dashboard(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("mfg:order:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    today = utcnow().date()
    orders = list(db.scalars(select(ProductionOrder).where(ProductionOrder.company_id == auth.company_id)))
    in_prog = sum(1 for o in orders if o.status == "IN_PROGRESS")
    blocked = sum(1 for o in orders if o.status == "MATERIAL_BLOCKED")
    completed = sum(1 for o in orders if o.status == "COMPLETED")
    overdue = sum(1 for o in orders if o.status not in ("COMPLETED", "CANCELLED") and o.planned_end < today)
    tot_prod = sum((o.produced_qty for o in orders if o.status == "COMPLETED"), ZERO)
    tot_scrap = sum((o.scrap_qty for o in orders if o.status == "COMPLETED"), ZERO)
    open_exc = db.scalar(select(func.count(ProductionException.id)).where(ProductionException.company_id == auth.company_id, ProductionException.status != "RESOLVED")) or 0
    return success_response(
        {
            "active_orders": sum(1 for o in orders if o.status not in ("COMPLETED", "CANCELLED")),
            "in_progress": in_prog,
            "material_blocked": blocked,
            "completed_orders": completed,
            "overdue_orders": overdue,
            "production_yield_pct": f"{calculate_yield_pct(tot_prod, tot_scrap):.2f}",
            "open_exceptions": open_exc,
        },
        request,
    )
