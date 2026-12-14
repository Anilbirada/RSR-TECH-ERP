"""MySQL 8.4 LTS Integration Test for Approval Engine, Encrypted Integrations & Global Executive BI."""
from tests.test_month2_foundation import _seed_tenant_admin, _seed_two_tenants


def test_approvals_encrypted_integrations_and_executive_bi_mysql(client):
    tc, PlatSession, TenSession = client
    t_a, _ = _seed_two_tenants(PlatSession, TenSession)
    _, comp_a, _ = _seed_tenant_admin(TenSession, t_a.id, "ceo@alpha.test", "ORG-BI", "COMP-BI")

    access = tc.post("/api/v1/auth/login", json={"tenant_slug": t_a.slug, "email": "ceo@alpha.test", "password": "StrongPass#2026"}).json()["data"]["access_token"]
    h = {"Authorization": f"Bearer {access}", "X-Company-Id": str(comp_a)}

    # 1. Approval Policy & Request workflow
    pol_id = tc.post("/api/v1/admin/approval-policies", headers=h, json={"module_name": "procurement", "document_type": "PURCHASE_ORDER", "min_amount": "10000.0000", "steps_json": [{"step": 1, "role": "CFO"}]}).json()["data"]["id"]
    req_id = tc.post("/api/v1/admin/approval-requests", headers=h, json={"policy_id": pol_id, "document_type": "PURCHASE_ORDER", "document_id": 101}).json()["data"]["id"]

    # Executive dashboard shows 1 pending approval
    dash1 = tc.get("/api/v1/reports/executive-dashboard", headers=h).json()["data"]
    assert dash1["pending_approvals"] == 1
    assert dash1["trial_balance_ok"] is True

    # Approve -> pending_approvals returns to 0
    assert tc.post(f"/api/v1/admin/approval-requests/{req_id}/decide", headers=h, json={"decision": "APPROVED", "remarks": "Approved by CEO"}).status_code == 200
    dash2 = tc.get("/api/v1/reports/executive-dashboard", headers=h).json()["data"]
    assert dash2["pending_approvals"] == 0

    # 2. Save encrypted integration -> listing never leaks secret
    assert tc.post("/api/v1/admin/integrations", headers=h, json={"provider_type": "WHATSAPP", "provider_name": "Meta Cloud API", "config_payload": {"api_token": "SUPER_SECRET_TOKEN"}}).status_code == 201
    int_list = tc.get("/api/v1/admin/integrations", headers=h)
    assert int_list.status_code == 200
    assert "SUPER_SECRET_TOKEN" not in int_list.text

    # 3. Export CSV
    csv_res = tc.get("/api/v1/reports/export/executive-summary.csv", headers=h)
    assert csv_res.status_code == 200
    assert "Metric,Value" in csv_res.text
