"""MySQL 8.4 LTS E2E Test for Workflow E — Employee Payroll (Hire-to-Pay -> Finance GL)."""
from datetime import date
from tests.test_month2_foundation import _seed_tenant_admin, _seed_two_tenants
from app.core.tenant import TenantContext, reset_tenant_context, set_tenant_context
from app.modules.organisation.models import FinancialPeriod, FiscalYear


def test_workflow_e_employee_payroll_mysql(client):
    tc, PlatSession, TenSession = client
    t_a, _ = _seed_two_tenants(PlatSession, TenSession)
    _, comp_a, _ = _seed_tenant_admin(TenSession, t_a.id, "hr@alpha.test", "ORG-HR", "COMP-HR")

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

    access = tc.post("/api/v1/auth/login", json={"tenant_slug": t_a.slug, "email": "hr@alpha.test", "password": "StrongPass#2026"}).json()["data"]["access_token"]
    h = {"Authorization": f"Bearer {access}", "X-Company-Id": str(comp_a)}

    assert tc.post("/api/v1/finance/accounts/seed-standard-coa", headers=h).status_code == 201

    # 1. Register Employee (Base 4800 + Allow 1200 = 6000, 10% tax)
    emp_id = tc.post(
        "/api/v1/hr/employees",
        headers=h,
        json={
            "employee_code": "EMP-001", "first_name": "Priya", "last_name": "Sharma",
            "email": "priya@alpha.test", "designation": "Lead Engineer", "date_of_joining": "2026-01-15",
            "base_salary": "4800.0000", "allowances": "1200.0000", "tax_deduction_pct": "10.0000",
        },
    ).json()["data"]["id"]

    # 2. Record Attendance with 240 mins overtime + Approved 2-day unpaid LOP leave
    assert tc.post("/api/v1/hr/attendance/clock", headers=h, json={"employee_id": emp_id, "attendance_date": "2026-08-10", "work_mode": "OFFICE", "status": "PRESENT", "overtime_mins": 240}).status_code == 201
    lv_id = tc.post("/api/v1/hr/leaves", headers=h, json={"employee_id": emp_id, "leave_type_code": "LOP", "start_date": "2026-08-12", "end_date": "2026-08-13", "total_days": "2.00", "is_unpaid_lop": True}).json()["data"]["id"]
    assert tc.post(f"/api/v1/hr/leaves/{lv_id}/approve", headers=h).status_code == 200

    # 3. Prepare & Post Payroll for 2026-08 -> Posts balanced Salary Expense / Tax Payable / Payroll Payable GL
    prep = tc.post("/api/v1/hr/payroll-runs/prepare", headers=h, json={"payroll_month": "2026-08"}).json()["data"]
    assert prep["total_gross"] == "5750.0000"
    assert prep["total_net"] == "5175.0000"

    post_res = tc.post(f"/api/v1/hr/payroll-runs/{prep['id']}/post", headers=h, json={"posting_date": "2026-08-31"})
    assert post_res.status_code == 200
    assert post_res.json()["data"]["journal_entry_id"] is not None

    # 4. Verify Trial Balance equilibrium (0.0000 diff)
    tb = tc.get("/api/v1/finance/reports/trial-balance", headers=h).json()["data"]
    assert tb["is_balanced"] is True
    assert tb["difference"] == "0.0000"
