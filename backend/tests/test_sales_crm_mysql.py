"""MySQL 8.4 LTS E2E Test for Workflow A — Lead to Revenue (CRM -> Sales -> Inventory -> Finance GL)."""
from datetime import date
from tests.test_month2_foundation import _seed_tenant_admin, _seed_two_tenants
from app.core.tenant import TenantContext, reset_tenant_context, set_tenant_context
from app.modules.organisation.models import FinancialPeriod, FiscalYear


def test_workflow_a_lead_to_revenue_mysql(client):
    tc, PlatSession, TenSession = client
    t_a, _ = _seed_two_tenants(PlatSession, TenSession)
    _, comp_a, _ = _seed_tenant_admin(TenSession, t_a.id, "sales@alpha.test", "ORG-O2C", "COMP-O2C")

    tok = set_tenant_context(TenantContext(tenant_id=t_a.id))
    try:
        with TenSession() as tdb:
            fy = FiscalYear(tenant_id=t_a.id, company_id=comp_a, name="FY2026", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31))
            tdb.add(fy)
            tdb.flush()
            tdb.add(FinancialPeriod(tenant_id=t_a.id, company_id=comp_a, fiscal_year_id=fy.id, period_name="FY26", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31), status="OPEN"))
            tdb.commit()
    finally:
        reset_tenant_context(tok)

    access = tc.post("/api/v1/auth/login", json={"tenant_slug": t_a.slug, "email": "sales@alpha.test", "password": "StrongPass#2026"}).json()["data"]["access_token"]
    h = {"Authorization": f"Bearer {access}", "X-Company-Id": str(comp_a)}

    assert tc.post("/api/v1/finance/accounts/seed-standard-coa", headers=h).status_code == 201
    uom_id = tc.post("/api/v1/inventory/uoms", headers=h, json={"code": "EA", "name": "Each"}).json()["data"]["id"]
    prod_id = tc.post("/api/v1/inventory/products", headers=h, json={"sku": "SRV-X1", "name": "Enterprise Server", "uom_id": uom_id, "purchase_cost": "1000.0000", "selling_price": "2000.0000"}).json()["data"]["id"]
    wh_id = tc.post("/api/v1/inventory/warehouses", headers=h, json={"code": "WH-1", "name": "Central Hub", "is_default": True}).json()["data"]["id"]
    # Stock 10 units @ 1000.0000
    assert tc.post("/api/v1/inventory/stock-adjustments", headers=h, json={"warehouse_id": wh_id, "product_id": prod_id, "qty_change": "10.0000", "unit_cost": "1000.0000"}).status_code == 201

    # 1. Lead -> Convert to Customer + Opportunity
    lead_id = tc.post("/api/v1/crm/leads", headers=h, json={"full_name": "Jane CTO", "company_name": "Apex Corp", "email": "jane@apex.test"}).json()["data"]["id"]
    conv = tc.post(f"/api/v1/crm/leads/{lead_id}/convert", headers=h, json={"credit_limit": "50000.0000", "opportunity_title": "Apex Server Deal", "expected_value": "4720.0000"}).json()["data"]
    cust_id = conv["customer_id"]

    # 2. Sales Order (2 units @ 2000 + 18% tax = 4720) -> Confirm (reserves stock) -> Deliver (issues stock + COGS GL)
    so_id = tc.post("/api/v1/sales/orders", headers=h, json={"customer_id": cust_id, "warehouse_id": wh_id, "product_id": prod_id, "order_date": "2026-07-01", "qty_ordered": "2.0000", "unit_price": "2000.0000", "tax_rate_pct": "18.0000"}).json()["data"]["id"]
    assert tc.post(f"/api/v1/sales/orders/{so_id}/confirm", headers=h).status_code == 200
    deliv = tc.post(f"/api/v1/sales/orders/{so_id}/deliver", headers=h, json={"delivery_date": "2026-07-02", "qty_to_deliver": "2.0000"})
    assert deliv.status_code == 201
    assert deliv.json()["data"]["cogs_amount"] == "2000.0000"

    # 3. Invoice -> Post (AR + Revenue + Tax GL) -> Payment Receipt (Bank + AR settlement GL)
    inv_id = tc.post("/api/v1/sales/invoices/from-order", headers=h, json={"sales_order_id": so_id, "invoice_date": "2026-07-02"}).json()["data"]["id"]
    assert tc.post(f"/api/v1/sales/invoices/{inv_id}/post", headers=h).status_code == 200
    pay = tc.post(f"/api/v1/sales/invoices/{inv_id}/payments", headers=h, json={"payment_date": "2026-07-05", "amount": "4720.0000", "payment_method": "BANK_TRANSFER"})
    assert pay.status_code == 201

    # 4. Verify real-time Finance P&L (Revenue 4000 - COGS 2000 = Net Profit 2000) & Trial Balance = 0.0000 diff
    pnl = tc.get("/api/v1/finance/reports/profit-and-loss", headers=h).json()["data"]
    assert pnl["total_revenue"] == "4000.0000"
    assert pnl["total_expenses"] == "2000.0000"
    assert pnl["net_profit"] == "2000.0000"

    tb = tc.get("/api/v1/finance/reports/trial-balance", headers=h).json()["data"]
    assert tb["is_balanced"] is True
    assert tb["difference"] == "0.0000"
