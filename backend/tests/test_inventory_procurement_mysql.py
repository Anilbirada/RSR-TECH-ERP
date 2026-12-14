"""MySQL 8.4 LTS Integration Tests for Workflow B (Procure-to-Pay) & Workflow C (Inventory Transfer)."""
from datetime import date
from tests.test_month2_foundation import _seed_tenant_admin, _seed_two_tenants
from app.core.tenant import TenantContext, reset_tenant_context, set_tenant_context
from app.modules.organisation.models import FinancialPeriod, FiscalYear


def test_workflow_b_p2p_and_workflow_c_transfer_mysql(client):
    tc, PlatSession, TenSession = client
    t_a, _ = _seed_two_tenants(PlatSession, TenSession)
    _, comp_a, _ = _seed_tenant_admin(TenSession, t_a.id, "ops@alpha.test", "ORG-P2P", "COMP-P2P")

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

    access = tc.post("/api/v1/auth/login", json={"tenant_slug": t_a.slug, "email": "ops@alpha.test", "password": "StrongPass#2026"}).json()["data"]["access_token"]
    h = {"Authorization": f"Bearer {access}", "X-Company-Id": str(comp_a)}

    assert tc.post("/api/v1/finance/accounts/seed-standard-coa", headers=h).status_code == 201
    uom_id = tc.post("/api/v1/inventory/uoms", headers=h, json={"code": "PCS", "name": "Pieces"}).json()["data"]["id"]
    prod_id = tc.post("/api/v1/inventory/products", headers=h, json={"sku": "STL-001", "name": "Steel Sheet", "uom_id": uom_id, "purchase_cost": "100.0000", "selling_price": "150.0000"}).json()["data"]["id"]
    wh1 = tc.post("/api/v1/inventory/warehouses", headers=h, json={"code": "WH-MAIN", "name": "Main Warehouse", "is_default": True}).json()["data"]["id"]
    wh2 = tc.post("/api/v1/inventory/warehouses", headers=h, json={"code": "WH-PLANT", "name": "Plant Floor"}).json()["data"]["id"]
    sup_id = tc.post("/api/v1/procurement/suppliers", headers=h, json={"supplier_code": "SUP-01", "company_name": "Global Steel Ltd", "gstin_tax_id": "29ABCDE1234F1Z5"}).json()["data"]["id"]

    # Workflow B: PO -> Approve -> GRN -> Post (updates Stock Ledger + GL) -> 3-Way Matched Vendor Bill -> Post (clears GRNI -> AP)
    po_id = tc.post("/api/v1/procurement/purchase-orders", headers=h, json={"supplier_id": sup_id, "order_date": "2026-06-01", "product_id": prod_id, "qty_ordered": "50.0000", "unit_price": "100.0000"}).json()["data"]["id"]
    assert tc.post(f"/api/v1/procurement/purchase-orders/{po_id}/approve", headers=h).status_code == 200
    grn_id = tc.post("/api/v1/procurement/grns", headers=h, json={"purchase_order_id": po_id, "warehouse_id": wh1, "received_date": "2026-06-02", "qty_received": "50.0000", "qc_status": "PASSED"}).json()["data"]["id"]
    grn_post = tc.post(f"/api/v1/procurement/grns/{grn_id}/post", headers=h)
    assert grn_post.status_code == 200
    assert grn_post.json()["data"]["journal_entry_id"] is not None

    bill_id = tc.post("/api/v1/procurement/vendor-invoices", headers=h, json={"supplier_id": sup_id, "purchase_order_id": po_id, "grn_id": grn_id, "bill_date": "2026-06-03", "due_date": "2026-07-03", "billed_qty": "50.0000", "billed_unit_price": "100.0000"}).json()["data"]["id"]
    bill_post = tc.post(f"/api/v1/procurement/vendor-invoices/{bill_id}/post", headers=h)
    assert bill_post.status_code == 200
    assert bill_post.json()["data"]["three_way_match"] == "MATCHED"

    # Workflow C: Transfer 20 units WH-MAIN -> WH-PLANT
    tr_id = tc.post("/api/v1/inventory/transfers", headers=h, json={"source_warehouse_id": wh1, "dest_warehouse_id": wh2, "product_id": prod_id, "qty": "20.0000"}).json()["data"]["id"]
    assert tc.post(f"/api/v1/inventory/transfers/{tr_id}/dispatch", headers=h).status_code == 200
    assert tc.post(f"/api/v1/inventory/transfers/{tr_id}/receive", headers=h).status_code == 200

    # Trial balance must still be 100% balanced (0.0000 diff)
    tb = tc.get("/api/v1/finance/reports/trial-balance", headers=h).json()["data"]
    assert tb["is_balanced"] is True
    assert tb["difference"] == "0.0000"
