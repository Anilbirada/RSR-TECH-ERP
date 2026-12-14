"""M11 Business Intelligence & Global Executive Reporting (100% Real-DB, Non-AI Release 1)."""
import csv
import io
from datetime import date
from decimal import Decimal
from typing import Dict, Optional
from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.database import get_tenant_db
from app.core.deps import AuthenticatedTenantUser, require_permission
from app.core.responses import success_response
from app.modules.administration.models import ApprovalRequest
from app.modules.crm.models import CrmLead, CrmOpportunity
from app.modules.finance.service import FinancePostingService
from app.modules.hr_payroll.models import Employee
from app.modules.inventory.models import Product, StockBalance
from app.modules.inventory.service import ZERO, q4
from app.modules.manufacturing.models import ProductionOrder
from app.modules.procurement.models import PurchaseOrder, VendorInvoice
from app.modules.projects.models import Project
from app.modules.sales.models import SalesInvoice, SalesOrder

router = APIRouter(prefix="/reports", tags=["M11 - BI & Executive Reporting"])


def _compute_executive_kpis(db: Session, company_id: int, as_of_date: Optional[date] = None) -> Dict:
    tb = FinancePostingService.trial_balance(db, company_id, as_of_date)
    rev = exp = cash_bank = ZERO
    for r in tb["rows"]:
        dr, cr = Decimal(r["debit"]), Decimal(r["credit"])
        if r["account_type"] == "REVENUE":
            rev += cr - dr
        elif r["account_type"] == "EXPENSE":
            exp += dr - cr
        elif r["code"] in ("1000", "1010"):
            cash_bank += dr - cr

    open_so = db.scalar(select(func.count(SalesOrder.id)).where(SalesOrder.company_id == company_id, SalesOrder.status.in_(["DRAFT", "CONFIRMED", "PARTIAL_DELIVERED"]))) or 0
    open_po = db.scalar(select(func.count(PurchaseOrder.id)).where(PurchaseOrder.company_id == company_id, PurchaseOrder.status.in_(["DRAFT", "APPROVED", "PARTIAL_RECEIVED"]))) or 0
    open_mo = db.scalar(select(func.count(ProductionOrder.id)).where(ProductionOrder.company_id == company_id, ProductionOrder.status.in_(["PLANNED", "MATERIAL_BLOCKED", "IN_PROGRESS", "QC_PENDING"]))) or 0

    open_sinvs = list(db.scalars(select(SalesInvoice).where(SalesInvoice.company_id == company_id, SalesInvoice.status.in_(["POSTED", "PARTIAL_PAID"]))))
    ar_total = sum((q4(i.grand_total - i.paid_amount) for i in open_sinvs), ZERO)

    open_vbills = list(db.scalars(select(VendorInvoice).where(VendorInvoice.company_id == company_id, VendorInvoice.status.in_(["POSTED", "PARTIAL_PAID"]))))
    ap_total = sum((q4(b.grand_total - b.paid_amount) for b in open_vbills), ZERO)

    bals = list(db.scalars(select(StockBalance).where(StockBalance.company_id == company_id)))
    inv_val = sum((q4(b.qty_on_hand * b.avg_unit_cost) for b in bals), ZERO)
    low_stock = db.scalar(
        select(func.count(StockBalance.id))
        .join(Product, Product.id == StockBalance.product_id)
        .where(StockBalance.company_id == company_id, StockBalance.qty_on_hand <= Product.reorder_level)
    ) or 0

    open_leads = db.scalar(select(func.count(CrmLead.id)).where(CrmLead.company_id == company_id, CrmLead.status.in_(["NEW", "CONTACTED", "QUALIFIED"]))) or 0
    open_opps = list(db.scalars(select(CrmOpportunity).where(CrmOpportunity.company_id == company_id, CrmOpportunity.status == "OPEN")))
    pipeline = sum((o.expected_value for o in open_opps), ZERO)

    total_employees = db.scalar(select(func.count(Employee.id)).where(Employee.company_id == company_id, Employee.employment_status == "ACTIVE")) or 0
    active_projects = db.scalar(select(func.count(Project.id)).where(Project.company_id == company_id, Project.status == "ACTIVE")) or 0
    pending_approvals = db.scalar(select(func.count(ApprovalRequest.id)).where(ApprovalRequest.company_id == company_id, ApprovalRequest.status == "PENDING")) or 0

    return {
        "as_of_date": as_of_date.isoformat() if as_of_date else None,
        "total_revenue": f"{q4(rev):.4f}",
        "total_expenses": f"{q4(exp):.4f}",
        "net_profit": f"{q4(rev - exp):.4f}",
        "cash_and_bank": f"{q4(cash_bank):.4f}",
        "open_sales_orders": open_so,
        "open_purchase_orders": open_po,
        "open_production_orders": open_mo,
        "outstanding_invoices": len(open_sinvs),
        "accounts_receivable": f"{q4(ar_total):.4f}",
        "accounts_payable": f"{q4(ap_total):.4f}",
        "inventory_valuation": f"{q4(inv_val):.4f}",
        "low_stock_items": low_stock,
        "open_leads": open_leads,
        "crm_pipeline_value": f"{q4(pipeline):.4f}",
        "total_employees": total_employees,
        "active_projects": active_projects,
        "pending_approvals": pending_approvals,
        "trial_balance_ok": tb["is_balanced"],
    }


def format_dict_to_csv(data: Dict) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Metric", "Value"])
    for k, v in data.items():
        writer.writerow([k, "" if v is None else str(v)])
    return buf.getvalue()


@router.get("/executive-dashboard")
def get_executive_dashboard(
    request: Request,
    as_of_date: Optional[date] = None,
    auth: AuthenticatedTenantUser = Depends(require_permission("reports:executive:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    return success_response(_compute_executive_kpis(db, auth.company_id, as_of_date), request)


@router.get("/export/executive-summary.csv")
def export_executive_summary_csv(
    as_of_date: Optional[date] = None,
    auth: AuthenticatedTenantUser = Depends(require_permission("reports:executive:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    kpis = _compute_executive_kpis(db, auth.company_id, as_of_date)
    csv_text = format_dict_to_csv(kpis)
    return StreamingResponse(
        iter([csv_text]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=rsr_executive_summary.csv"},
    )
