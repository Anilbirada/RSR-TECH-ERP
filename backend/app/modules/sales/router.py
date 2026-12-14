from datetime import date, timedelta
from decimal import Decimal
from typing import Optional
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.database import get_tenant_db
from app.core.deps import AuthenticatedTenantUser, require_permission
from app.core.responses import AppError, success_response
from app.modules.inventory.service import ZERO, q4
from app.modules.sales.models import CustomerPayment, DeliveryNote, SalesInvoice, SalesOrder
from app.modules.sales.service import SalesOrderToCashService, calculate_order_totals

router = APIRouter(prefix="/sales", tags=["M05 - Sales Management"])


class SalesOrderCreate(BaseModel):
    customer_id: int
    warehouse_id: int
    product_id: int
    order_date: date
    qty_ordered: Decimal = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0)
    tax_rate_pct: Decimal = Field(default=ZERO, ge=0, le=100)


class DeliverOrderReq(BaseModel):
    delivery_date: date
    qty_to_deliver: Decimal = Field(..., gt=0)


class InvoiceFromOrderReq(BaseModel):
    sales_order_id: int
    invoice_date: date
    due_date: Optional[date] = None


class PaymentCreateReq(BaseModel):
    payment_date: date
    amount: Decimal = Field(..., gt=0)
    payment_method: str = Field(default="BANK_TRANSFER", pattern="^(BANK_TRANSFER|CARD|CASH|CHEQUE)$")


@router.get("/orders")
def list_sales_orders(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("sales:order:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(SalesOrder).where(SalesOrder.company_id == auth.company_id).order_by(SalesOrder.id.desc())))
    return success_response(
        [
            {
                "id": o.id,
                "order_number": o.order_number,
                "customer_id": o.customer_id,
                "order_date": o.order_date.isoformat(),
                "qty_ordered": f"{o.qty_ordered:.4f}",
                "qty_delivered": f"{o.qty_delivered:.4f}",
                "grand_total": f"{o.grand_total:.4f}",
                "status": o.status,
            }
            for o in rows
        ],
        request,
    )


@router.post("/orders")
def create_sales_order(
    body: SalesOrderCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("sales:order:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    cnt = db.scalar(select(func.count(SalesOrder.id)).where(SalesOrder.company_id == auth.company_id)) or 0
    sub, tax, grand = calculate_order_totals(body.qty_ordered, body.unit_price, body.tax_rate_pct)
    so = SalesOrder(
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        order_number=f"SO-{body.order_date.year}-{cnt + 1:06d}",
        subtotal=sub,
        tax_total=tax,
        grand_total=grand,
        status="DRAFT",
        **body.model_dump(),
    )
    db.add(so)
    db.commit()
    return success_response(
        {"id": so.id, "order_number": so.order_number, "grand_total": f"{so.grand_total:.4f}", "status": so.status},
        request,
        status_code=201,
    )


@router.post("/orders/{order_id}/confirm")
def confirm_sales_order(
    order_id: int,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("sales:order:approve", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    so = SalesOrderToCashService.confirm_sales_order(db, auth.tenant.id, auth.company_id, order_id)
    db.commit()
    return success_response({"id": so.id, "order_number": so.order_number, "status": so.status}, request)


@router.post("/orders/{order_id}/deliver")
def deliver_sales_order(
    order_id: int,
    body: DeliverOrderReq,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("sales:order:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    dn = SalesOrderToCashService.deliver_sales_order(
        db, auth.tenant.id, auth.company_id, order_id, body.delivery_date, body.qty_to_deliver, auth.user.id, request
    )
    db.commit()
    return success_response(
        {"delivery_id": dn.id, "delivery_number": dn.delivery_number, "cogs_amount": f"{dn.cogs_amount:.4f}", "journal_entry_id": dn.journal_entry_id},
        request,
        status_code=201,
    )


@router.get("/invoices")
def list_sales_invoices(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("sales:invoice:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(SalesInvoice).where(SalesInvoice.company_id == auth.company_id).order_by(SalesInvoice.id.desc())))
    return success_response(
        [
            {
                "id": i.id,
                "invoice_number": i.invoice_number,
                "customer_id": i.customer_id,
                "invoice_date": i.invoice_date.isoformat(),
                "due_date": i.due_date.isoformat(),
                "grand_total": f"{i.grand_total:.4f}",
                "paid_amount": f"{i.paid_amount:.4f}",
                "outstanding": f"{q4(i.grand_total - i.paid_amount):.4f}",
                "status": i.status,
                "journal_entry_id": i.journal_entry_id,
            }
            for i in rows
        ],
        request,
    )


@router.post("/invoices/from-order")
def create_invoice_from_order(
    body: InvoiceFromOrderReq,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("sales:invoice:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    so = db.scalar(select(SalesOrder).where(SalesOrder.id == body.sales_order_id, SalesOrder.company_id == auth.company_id))
    if not so:
        raise AppError("SO_NOT_FOUND", "Sales order not found.", status_code=404)
    cnt = db.scalar(select(func.count(SalesInvoice.id)).where(SalesInvoice.company_id == auth.company_id)) or 0
    inv = SalesInvoice(
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        invoice_number=f"INV-{body.invoice_date.year}-{cnt + 1:06d}",
        customer_id=so.customer_id,
        sales_order_id=so.id,
        invoice_date=body.invoice_date,
        due_date=body.due_date or (body.invoice_date + timedelta(days=30)),
        subtotal=so.subtotal,
        tax_total=so.tax_total,
        grand_total=so.grand_total,
        status="DRAFT",
    )
    db.add(inv)
    db.commit()
    return success_response({"id": inv.id, "invoice_number": inv.invoice_number, "grand_total": f"{inv.grand_total:.4f}"}, request, status_code=201)


@router.post("/invoices/{invoice_id}/post")
def post_sales_invoice(
    invoice_id: int,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("sales:invoice:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    inv = SalesOrderToCashService.post_sales_invoice(db, auth.tenant.id, auth.company_id, invoice_id, auth.user.id, request)
    db.commit()
    return success_response({"id": inv.id, "invoice_number": inv.invoice_number, "status": inv.status, "journal_entry_id": inv.journal_entry_id}, request)


@router.post("/invoices/{invoice_id}/payments")
def record_invoice_payment(
    invoice_id: int,
    body: PaymentCreateReq,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("sales:invoice:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    pay = SalesOrderToCashService.record_payment(
        db, auth.tenant.id, auth.company_id, invoice_id, body.payment_date, body.amount, body.payment_method, auth.user.id, request
    )
    db.commit()
    return success_response({"payment_id": pay.id, "payment_number": pay.payment_number, "amount": f"{pay.amount:.4f}", "journal_entry_id": pay.journal_entry_id}, request, status_code=201)


@router.get("/dashboard")
def sales_dashboard(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("sales:order:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    open_orders = db.scalar(select(func.count(SalesOrder.id)).where(SalesOrder.company_id == auth.company_id, SalesOrder.status.in_(["DRAFT", "CONFIRMED", "PARTIAL_DELIVERED"]))) or 0
    invs = list(db.scalars(select(SalesInvoice).where(SalesInvoice.company_id == auth.company_id, SalesInvoice.status.in_(["POSTED", "PARTIAL_PAID", "PAID"]))))
    total_billed = sum((i.grand_total for i in invs), ZERO)
    total_ar = sum((q4(i.grand_total - i.paid_amount) for i in invs if i.status != "PAID"), ZERO)
    return success_response(
        {
            "open_sales_orders": open_orders,
            "total_invoiced": f"{q4(total_billed):.4f}",
            "accounts_receivable": f"{q4(total_ar):.4f}",
            "invoice_count": len(invs),
        },
        request,
    )
