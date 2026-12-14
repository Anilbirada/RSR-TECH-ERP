"""MySQL 8.4 LTS Integration Tests for M03 Finance & Accounting."""
from datetime import date
from tests.test_month2_foundation import _seed_tenant_admin, _seed_two_tenants
from app.core.tenant import TenantContext, reset_tenant_context, set_tenant_context
from app.modules.organisation.models import FinancialPeriod, FiscalYear


def test_finance_double_entry_immutability_reversal_and_statements_mysql(client):
    tc, PlatSession, TenSession = client
    t_a, _ = _seed_two_tenants(PlatSession, TenSession)
    _, comp_a, _ = _seed_tenant_admin(TenSession, t_a.id, "cfo@alpha.test", "ORG-FA", "COMP-FA")

    # Open FY2026 period for comp_a
    tok = set_tenant_context(TenantContext(tenant_id=t_a.id))
    try:
        with TenSession() as tdb:
            fy = FiscalYear(tenant_id=t_a.id, company_id=comp_a, name="FY2026", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31))
            tdb.add(fy)
            tdb.flush()
            fp = FinancialPeriod(
                tenant_id=t_a.id, company_id=comp_a, fiscal_year_id=fy.id,
                period_name="FY26-FULL", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31), status="OPEN"
            )
            tdb.add(fp)
            tdb.commit()
            period_id = fp.id
    finally:
        reset_tenant_context(tok)

    access = tc.post("/api/v1/auth/login", json={"tenant_slug": t_a.slug, "email": "cfo@alpha.test", "password": "StrongPass#2026"}).json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {access}", "X-Company-Id": str(comp_a)}

    # Seed standard COA
    assert tc.post("/api/v1/finance/accounts/seed-standard-coa", headers=headers).status_code == 201
    accounts = {a["code"]: a["id"] for a in tc.get("/api/v1/finance/accounts", headers=headers).json()["data"]}

    # Post balanced Revenue journal (Dr Bank 1010 = 5000, Cr Sales Revenue 4000 = 5000)
    je_res = tc.post(
        "/api/v1/finance/journal-entries",
        headers={**headers, "Idempotency-Key": "inv-001-post"},
        json={
            "posting_date": "2026-06-15",
            "narration": "Enterprise license invoice receipt",
            "auto_post": True,
            "lines": [
                {"account_id": accounts["1010"], "debit_txn": "5000.0000"},
                {"account_id": accounts["4000"], "credit_txn": "5000.0000"},
            ],
        },
    )
    assert je_res.status_code == 201
    je_id = je_res.json()["data"]["id"]

    # Posted journal cannot be deleted (immutability)
    del_res = tc.delete(f"/api/v1/finance/journal-entries/{je_id}", headers=headers)
    assert del_res.status_code == 409
    assert del_res.json()["error"]["code"] == "JOURNAL_IMMUTABLE"

    # Trial Balance & Balance Sheet must balance to 0.0000
    tb = tc.get("/api/v1/finance/reports/trial-balance", headers=headers).json()["data"]
    assert tb["is_balanced"] is True
    assert tb["difference"] == "0.0000"
    assert tb["total_debit"] == "5000.0000"

    bs = tc.get("/api/v1/finance/reports/balance-sheet", headers=headers).json()["data"]
    assert bs["is_balanced"] is True
    assert bs["total_assets"] == "5000.0000"
    assert bs["current_earnings"] == "5000.0000"

    # Reverse the posted journal -> net revenue returns to 0.0000
    rev = tc.post(
        f"/api/v1/finance/journal-entries/{je_id}/reverse",
        headers=headers,
        json={"reversal_date": "2026-06-16", "reason": "Duplicate entry correction"},
    )
    assert rev.status_code == 201
    pnl = tc.get("/api/v1/finance/reports/profit-and-loss", headers=headers).json()["data"]
    assert pnl["net_profit"] == "0.0000"

    # Close financial period -> subsequent posting rejected with FINANCE_PERIOD_CLOSED
    assert tc.post(f"/api/v1/org/financial-periods/{period_id}/close", headers=headers).status_code == 200
    closed_try = tc.post(
        "/api/v1/finance/journal-entries",
        headers=headers,
        json={
            "posting_date": "2026-06-20",
            "auto_post": True,
            "lines": [
                {"account_id": accounts["1010"], "debit_txn": "100.0000"},
                {"account_id": accounts["4000"], "credit_txn": "100.0000"},
            ],
        },
    )
    assert closed_try.status_code == 422
    assert closed_try.json()["error"]["code"] == "FINANCE_PERIOD_CLOSED"
