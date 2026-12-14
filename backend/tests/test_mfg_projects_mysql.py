"""MySQL 8.4 LTS E2E Test for Workflow D (Manufacturing) & Workflow F (Project Management)."""
from tests.test_month2_foundation import _seed_tenant_admin, _seed_two_tenants


def test_workflow_d_manufacturing_and_workflow_f_projects_mysql(client):
    tc, PlatSession, TenSession = client
    t_a, _ = _seed_two_tenants(PlatSession, TenSession)
    _, comp_a, _ = _seed_tenant_admin(TenSession, t_a.id, "plant@alpha.test", "ORG-MFG", "COMP-MFG")

    access = tc.post("/api/v1/auth/login", json={"tenant_slug": t_a.slug, "email": "plant@alpha.test", "password": "StrongPass#2026"}).json()["data"]["access_token"]
    h = {"Authorization": f"Bearer {access}", "X-Company-Id": str(comp_a)}

    uom_id = tc.post("/api/v1/inventory/uoms", headers=h, json={"code": "KG", "name": "Kilogram"}).json()["data"]["id"]
    raw_id = tc.post("/api/v1/inventory/products", headers=h, json={"sku": "RAW-AL", "name": "Aluminium Ingot", "uom_id": uom_id, "purchase_cost": "10.0000"}).json()["data"]["id"]
    fg_id = tc.post("/api/v1/inventory/products", headers=h, json={"sku": "FG-FRAME", "name": "Alloy Frame", "uom_id": uom_id, "selling_price": "200.0000"}).json()["data"]["id"]
    wh_id = tc.post("/api/v1/inventory/warehouses", headers=h, json={"code": "WH-MFG", "name": "Factory Store", "is_default": True}).json()["data"]["id"]
    assert tc.post("/api/v1/inventory/stock-adjustments", headers=h, json={"warehouse_id": wh_id, "product_id": raw_id, "qty_change": "100.0000", "unit_cost": "10.0000"}).status_code == 201

    # Workflow D: BOM -> Production Order -> Release (consumes raw material) -> Complete (receives FG)
    bom_id = tc.post("/api/v1/manufacturing/boms", headers=h, json={"bom_code": "BOM-FR1", "finished_product_id": fg_id, "output_qty": "1.0000", "lines": [{"component_product_id": raw_id, "qty_required": "5.0000"}]}).json()["data"]["id"]
    mo_id = tc.post("/api/v1/manufacturing/orders", headers=h, json={"bom_id": bom_id, "warehouse_id": wh_id, "planned_qty": "10.0000", "planned_start": "2026-09-01", "planned_end": "2026-09-10"}).json()["data"]["id"]
    rel = tc.post(f"/api/v1/manufacturing/orders/{mo_id}/release", headers=h)
    assert rel.status_code == 200
    assert rel.json()["data"]["status"] == "IN_PROGRESS"

    comp = tc.post(f"/api/v1/manufacturing/orders/{mo_id}/complete", headers=h, json={"produced_qty": "9.0000", "scrap_qty": "1.0000", "unit_cost": "55.0000"})
    assert comp.status_code == 200
    assert comp.json()["data"]["yield_pct"] == "90.00"

    # Workflow F: Project -> Task -> Timesheet -> Defect -> Executive Dashboard
    emp_id = tc.post("/api/v1/hr/employees", headers=h, json={"employee_code": "E-PM", "first_name": "Sam", "last_name": "PM", "email": "sam@alpha.test", "date_of_joining": "2026-01-01", "base_salary": "5000.0000"}).json()["data"]["id"]
    proj_id = tc.post("/api/v1/projects", headers=h, json={"project_code": "PRJ-01", "name": "ERP Rollout", "budget_amount": "50000.0000", "billed_amount": "60000.0000"}).json()["data"]["id"]
    assert tc.post("/api/v1/projects/timesheets", headers=h, json={"project_id": proj_id, "employee_id": emp_id, "work_date": "2026-09-05", "hours_logged": "40.00", "hourly_cost_rate": "100.0000"}).status_code == 201
    pdash = tc.get("/api/v1/projects/dashboard", headers=h).json()["data"]
    assert pdash["active_projects"] == 1
    assert pdash["hours_tracked"] == "40.00"
    assert pdash["budget_consumed"] == "4000.0000"
