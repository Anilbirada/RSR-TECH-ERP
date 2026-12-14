from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.core.database import get_tenant_db
from app.core.deps import AuthenticatedTenantUser, get_current_tenant_user
from app.core.responses import success_response

router = APIRouter(prefix="/search", tags=["Universal Business Search"])


def _has_perm(auth: AuthenticatedTenantUser, perm_code: str) -> bool:
    return "*" in auth.permissions or perm_code in auth.permissions


@router.get("")
def universal_search(
    request: Request,
    q: str = Query(..., min_length=1, max_length=120),
    category: Optional[str] = Query(default=None),
    limit: int = Query(default=5, ge=1, le=20),
    auth: AuthenticatedTenantUser = Depends(get_current_tenant_user),
    db: Session = Depends(get_tenant_db),
):
    """Permission-aware universal search across ERP & CRM entities scoped to active tenant and company."""
    term = f"%{q.strip()}%"
    cid = auth.company_id
    cat_filter = category.lower().strip() if category else None
    results: List[dict] = []

    if cid is None:
        return success_response({"query": q, "results": [], "total": 0}, request)

    if (not cat_filter or cat_filter == "products") and _has_perm(auth, "inventory:product:read"):
        from app.modules.inventory.models import Product

        rows = list(db.scalars(select(Product).where(Product.company_id == cid, or_(Product.name.ilike(term), Product.sku.ilike(term))).limit(limit)))
        for p in rows:
            results.append({"category": "Products", "id": p.id, "title": p.name, "subtitle": f"SKU: {p.sku} · {p.product_type}", "path": "/app/inventory"})

    if (not cat_filter or cat_filter == "warehouses") and _has_perm(auth, "inventory:warehouse:read"):
        from app.modules.inventory.models import Warehouse

        rows = list(db.scalars(select(Warehouse).where(Warehouse.company_id == cid, or_(Warehouse.name.ilike(term), Warehouse.code.ilike(term))).limit(limit)))
        for w in rows:
            results.append({"category": "Warehouses", "id": w.id, "title": w.name, "subtitle": f"Code: {w.code}", "path": "/app/inventory"})

    if (not cat_filter or cat_filter == "suppliers") and _has_perm(auth, "procurement:supplier:read"):
        from app.modules.procurement.models import Supplier

        rows = list(db.scalars(select(Supplier).where(Supplier.company_id == cid, or_(Supplier.company_name.ilike(term), Supplier.supplier_code.ilike(term))).limit(limit)))
        for s in rows:
            results.append({"category": "Suppliers", "id": s.id, "title": s.company_name, "subtitle": f"Code: {s.supplier_code}", "path": "/app/procurement"})

    if (not cat_filter or cat_filter == "purchase_orders") and _has_perm(auth, "procurement:po:read"):
        from app.modules.procurement.models import PurchaseOrder

        rows = list(db.scalars(select(PurchaseOrder).where(PurchaseOrder.company_id == cid, PurchaseOrder.po_number.ilike(term)).limit(limit)))
        for po in rows:
            results.append({"category": "Purchase Orders", "id": po.id, "title": po.po_number, "subtitle": f"Status: {po.status} · Total: {po.grand_total:.2f}", "path": "/app/procurement"})

    if (not cat_filter or cat_filter == "customers") and _has_perm(auth, "crm:customer:read"):
        from app.modules.crm.models import Customer

        rows = list(db.scalars(select(Customer).where(Customer.company_id == cid, or_(Customer.name.ilike(term), Customer.customer_code.ilike(term))).limit(limit)))
        for c in rows:
            results.append({"category": "Customers", "id": c.id, "title": c.name, "subtitle": f"Code: {c.customer_code} · {c.customer_type}", "path": "/app/crm"})

    if (not cat_filter or cat_filter == "leads") and _has_perm(auth, "crm:lead:read"):
        from app.modules.crm.models import CrmLead

        rows = list(db.scalars(select(CrmLead).where(CrmLead.company_id == cid, or_(CrmLead.full_name.ilike(term), CrmLead.company_name.ilike(term), CrmLead.lead_code.ilike(term))).limit(limit)))
        for ld in rows:
            results.append({"category": "Leads", "id": ld.id, "title": f"{ld.full_name} ({ld.company_name or ld.lead_code})", "subtitle": f"Status: {ld.status} · Score: {ld.score}", "path": "/app/crm"})

    if (not cat_filter or cat_filter == "sales_orders") and _has_perm(auth, "sales:order:read"):
        from app.modules.sales.models import SalesOrder

        rows = list(db.scalars(select(SalesOrder).where(SalesOrder.company_id == cid, SalesOrder.order_number.ilike(term)).limit(limit)))
        for so in rows:
            results.append({"category": "Sales Orders", "id": so.id, "title": so.order_number, "subtitle": f"Status: {so.status} · Total: {so.grand_total:.2f}", "path": "/app/sales"})

    if (not cat_filter or cat_filter == "invoices") and _has_perm(auth, "sales:invoice:read"):
        from app.modules.sales.models import SalesInvoice

        rows = list(db.scalars(select(SalesInvoice).where(SalesInvoice.company_id == cid, SalesInvoice.invoice_number.ilike(term)).limit(limit)))
        for inv in rows:
            results.append({"category": "Invoices", "id": inv.id, "title": inv.invoice_number, "subtitle": f"Status: {inv.status} · Total: {inv.grand_total:.2f}", "path": "/app/sales"})

    if (not cat_filter or cat_filter == "employees") and _has_perm(auth, "hr:employee:read"):
        from app.modules.hr_payroll.models import Employee

        rows = list(db.scalars(select(Employee).where(Employee.company_id == cid, or_(Employee.first_name.ilike(term), Employee.last_name.ilike(term), Employee.employee_code.ilike(term), Employee.email.ilike(term))).limit(limit)))
        for e in rows:
            results.append({"category": "Employees", "id": e.id, "title": f"{e.first_name} {e.last_name}", "subtitle": f"{e.employee_code} · {e.designation or 'Staff'}", "path": "/app/hr"})

    if (not cat_filter or cat_filter == "production") and _has_perm(auth, "mfg:order:read"):
        from app.modules.manufacturing.models import ProductionOrder

        rows = list(db.scalars(select(ProductionOrder).where(ProductionOrder.company_id == cid, ProductionOrder.order_number.ilike(term)).limit(limit)))
        for mo in rows:
            results.append({"category": "Production Orders", "id": mo.id, "title": mo.order_number, "subtitle": f"Status: {mo.status} · Planned: {mo.planned_qty:.2f}", "path": "/app/manufacturing"})

    if (not cat_filter or cat_filter == "projects") and _has_perm(auth, "projects:project:read"):
        from app.modules.projects.models import Project, ProjectTask

        p_rows = list(db.scalars(select(Project).where(Project.company_id == cid, or_(Project.name.ilike(term), Project.project_code.ilike(term))).limit(limit)))
        for pr in p_rows:
            results.append({"category": "Projects", "id": pr.id, "title": pr.name, "subtitle": f"Code: {pr.project_code} · {pr.status}", "path": "/app/projects"})
        t_rows = list(
            db.scalars(
                select(ProjectTask)
                .join(Project, Project.id == ProjectTask.project_id)
                .where(Project.company_id == cid, ProjectTask.title.ilike(term))
                .limit(limit)
            )
        )
        for tk in t_rows:
            results.append({"category": "Tasks", "id": tk.id, "title": tk.title, "subtitle": f"Status: {tk.status}", "path": "/app/projects"})

    return success_response({"query": q, "total": len(results), "results": results}, request)
