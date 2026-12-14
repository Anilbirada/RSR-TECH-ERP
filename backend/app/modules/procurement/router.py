from datetime import date
from decimal import Decimal
from typing import Any, Optional
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.database import get_tenant_db
from app.core.deps import AuthenticatedTenantUser, require_permission
from app.core.responses import AppError, success_response
from app.modules.inventory.service import ZERO, q4
from app.modules.procurement.models import GoodsReceiptNote, PurchaseOrder, Supplier, VendorInvoice
from app.modules.procurement.service import ProcurementService

router = APIRouter(prefix="/procurement", tags=["M06 - Procurement & Purchase"])


class SupplierCreate(BaseModel):
    supplier_code: str = Field(..., min_length=2, max_length=60)
    company_name: str = Field(..., min_length=2, max_length=220)
    gstin_tax_id: Optional[str] = None
    pan_number: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    bank_details_json: Optional[Any] = None
    payment_terms: int = 30


class PoCreate(BaseModel):
    supplier_id: int
    order_date: date
    expected_date: Optional[date] = None
    product_id: int
    qty_ordered: Decimal = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0)


class GrnCreate(BaseModel):
    purchase_order_id: int
    warehouse_id: int
    received_date: date
    qty_received: Decimal = Field(..., gt=0)
    qc_status: str = Field(default="PASSED", pattern="^(PENDING|PASSED|REJECTED)$")


class VendorInvoiceCreate(BaseModel):
    supplier_id: int
    purchase_order_id: Optional[int] = None
    grn_id: Optional[int] = None
    bill_date: date
    due_date: date
    billed_qty: Decimal = Field(..., gt=0)
    billed_unit_price: Decimal = Field(..., ge=0)


@router.get("/suppliers")
def list_suppliers(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("procurement:supplier:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(Supplier).where(Supplier.company_id == auth.company_id).order_by(Supplier.id.desc())))
    return success_response(
        [
            {
                "id": s.id,
                "supplier_code": s.supplier_code,
                "company_name": s.company_name,
                "gstin_tax_id": s.gstin_tax_id,
                "pan_number": s.pan_number,
                "email": s.email,
                "payment_terms": s.payment_terms,
                "status": s.status,
            }
            for s in rows
        ],
        request,
    )


@router.post("/suppliers")
def create_supplier(
    body: SupplierCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("procurement:supplier:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    dup = db.scalar(select(Supplier).where(Supplier.company_id == auth.company_id, Supplier.supplier_code == body.supplier_code.upper()))
    if dup:
        raise AppError("SUPPLIER_DUPLICATE_CODE", "Supplier code already exists.", status_code=409)
    s = Supplier(tenant_id=auth.tenant.id, company_id=auth.company_id, **{**body.model_dump(), "supplier_code": body.supplier_code.upper()})
    db.add(s)
    db.commit()
    return success_response({"id": s.id, "supplier_code": s.supplier_code, "company_name": s.company_name}, request, status_code=201)


@router.get("/purchase-orders")
def list_purchase_orders(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("procurement:po:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(PurchaseOrder).where(PurchaseOrder.company_id == auth.company_id).order_by(PurchaseOrder.id.desc())))
    return success_response(
        [
            {
                "id": p.id,
                "po_number": p.po_number,
                "supplier_id": p.supplier_id,
                "product_id": p.product_id,
                "order_date": p.order_date.isoformat(),
                "qty_ordered": f"{p.qty_ordered:.4f}",
                "qty_received": f"{p.qty_received:.4f}",
                "unit_price": f"{p.unit_price:.4f}",
                "grand_total": f"{p.grand_total:.4f}",
                "status": p.status,
            }
            for p in rows
        ],
        request,
    )


@router.post("/purchase-orders")
def create_purchase_order(
    body: PoCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("procurement:po:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    cnt = db.scalar(select(func.count(PurchaseOrder.id)).where(PurchaseOrder.company_id == auth.company_id)) or 0
    total = q4(body.qty_ordered * body.unit_price)
    po = PurchaseOrder(
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        po_number=f"PO-{body.order_date.year}-{cnt + 1:06d}",
        grand_total=total,
        status="DRAFT",
        **body.model_dump(),
    )
    db.add(po)
    db.commit()
    return success_response({"id": po.id, "po_number": po.po_number, "grand_total": f"{po.grand_total:.4f}", "status": po.status}, request, status_code=201)


@router.post("/purchase-orders/{po_id}/approve")
def approve_purchase_order(
    po_id: int,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("procurement:po:approve", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    po = db.scalar(select(PurchaseOrder).where(PurchaseOrder.id == po_id, PurchaseOrder.company_id == auth.company_id))
    if not po:
        raise AppError("PO_NOT_FOUND", "Purchase order not found.", status_code=404)
    po.status = "APPROVED"
    db.commit()
    return success_response({"id": po.id, "po_number": po.po_number, "status": po.status}, request)


@router.get("/grns")
def list_grns(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("procurement:grn:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(GoodsReceiptNote).where(GoodsReceiptNote.company_id == auth.company_id).order_by(GoodsReceiptNote.id.desc())))
    return success_response(
        [
            {
                "id": g.id,
                "grn_number": g.grn_number,
                "purchase_order_id": g.purchase_order_id,
                "warehouse_id": g.warehouse_id,
                "received_date": g.received_date.isoformat(),
                "qty_received": f"{g.qty_received:.4f}",
                "qc_status": g.qc_status,
                "status": g.status,
                "journal_entry_id": g.journal_entry_id,
            }
            for g in rows
        ],
        request,
    )


@router.post("/grns")
def create_grn(
    body: GrnCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("procurement:grn:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    cnt = db.scalar(select(func.count(GoodsReceiptNote.id)).where(GoodsReceiptNote.company_id == auth.company_id)) or 0
    grn = GoodsReceiptNote(
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        grn_number=f"GRN-{body.received_date.year}-{cnt + 1:06d}",
        status="DRAFT",
        **body.model_dump(),
    )
    db.add(grn)
    db.commit()
    return success_response({"id": grn.id, "grn_number": grn.grn_number, "status": grn.status}, request, status_code=201)


@router.post("/grns/{grn_id}/post")
def post_grn(
    grn_id: int,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("procurement:grn:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    grn = ProcurementService.post_grn(db, auth.tenant.id, auth.company_id, grn_id, auth.user.id, request)
    db.commit()
    return success_response({"id": grn.id, "grn_number": grn.grn_number, "status": grn.status, "journal_entry_id": grn.journal_entry_id}, request)


@router.get("/vendor-invoices")
def list_vendor_invoices(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("procurement:bill:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(VendorInvoice).where(VendorInvoice.company_id == auth.company_id).order_by(VendorInvoice.id.desc())))
    return success_response(
        [
            {
                "id": b.id,
                "bill_number": b.bill_number,
                "supplier_id": b.supplier_id,
                "purchase_order_id": b.purchase_order_id,
                "grn_id": b.grn_id,
                "bill_date": b.bill_date.isoformat(),
                "grand_total": f"{b.grand_total:.4f}",
                "three_way_match": b.three_way_match,
                "status": b.status,
                "journal_entry_id": b.journal_entry_id,
            }
            for b in rows
        ],
        request,
    )


@router.post("/vendor-invoices")
def create_vendor_invoice(
    body: VendorInvoiceCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("procurement:bill:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    cnt = db.scalar(select(func.count(VendorInvoice.id)).where(VendorInvoice.company_id == auth.company_id)) or 0
    total = q4(body.billed_qty * body.billed_unit_price)
    bill = VendorInvoice(
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        bill_number=f"BILL-{body.bill_date.year}-{cnt + 1:06d}",
        grand_total=total,
        status="DRAFT",
        **body.model_dump(),
    )
    db.add(bill)
    db.commit()
    return success_response({"id": bill.id, "bill_number": bill.bill_number, "grand_total": f"{bill.grand_total:.4f}"}, request, status_code=201)


@router.post("/vendor-invoices/{bill_id}/post")
def post_vendor_invoice(
    bill_id: int,
    request: Request,
    override_match: bool = False,
    auth: AuthenticatedTenantUser = Depends(require_permission("procurement:bill:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    bill = ProcurementService.post_vendor_invoice(
        db, auth.tenant.id, auth.company_id, bill_id, auth.user.id, override_match=override_match, request=request
    )
    db.commit()
    return success_response(
        {"id": bill.id, "bill_number": bill.bill_number, "three_way_match": bill.three_way_match, "status": bill.status},
        request,
    )


@router.get("/dashboard")
def procurement_dashboard(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("procurement:po:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    total_suppliers = db.scalar(select(func.count(Supplier.id)).where(Supplier.company_id == auth.company_id)) or 0
    active_suppliers = db.scalar(select(func.count(Supplier.id)).where(Supplier.company_id == auth.company_id, Supplier.status == "ACTIVE")) or 0
    open_pos = db.scalar(select(func.count(PurchaseOrder.id)).where(PurchaseOrder.company_id == auth.company_id, PurchaseOrder.status.in_(["DRAFT", "APPROVED", "PARTIAL_RECEIVED"]))) or 0
    pending_grns = db.scalar(select(func.count(GoodsReceiptNote.id)).where(GoodsReceiptNote.company_id == auth.company_id, GoodsReceiptNote.status == "DRAFT")) or 0
    bills = list(db.scalars(select(VendorInvoice).where(VendorInvoice.company_id == auth.company_id, VendorInvoice.status.in_(["POSTED", "PARTIAL_PAID"]))))
    outstanding_ap = sum((q4(b.grand_total - b.paid_amount) for b in bills), ZERO)
    return success_response(
        {
            "total_suppliers": total_suppliers,
            "active_suppliers": active_suppliers,
            "open_purchase_orders": open_pos,
            "pending_grns": pending_grns,
            "outstanding_payables": f"{outstanding_ap:.4f}",
        },
        request,
    )
