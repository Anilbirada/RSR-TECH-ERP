from app.main import app
from app.modules.reporting.router import format_dict_to_csv


def test_executive_csv_export_formatting():
    csv_text = format_dict_to_csv({"total_revenue": "12500.0000", "net_profit": "4500.0000", "open_leads": 7})
    lines = [l.strip() for l in csv_text.strip().splitlines()]
    assert lines[0] == "Metric,Value"
    assert "total_revenue,12500.0000" in lines
    assert "net_profit,4500.0000" in lines
    assert "open_leads,7" in lines


def test_openapi_registers_month8_9_approvals_integrations_and_bi_routes():
    paths = set(app.openapi()["paths"].keys())
    expected = {
        "/api/v1/admin/approval-policies",
        "/api/v1/admin/approval-requests",
        "/api/v1/admin/approval-requests/{req_id}/decide",
        "/api/v1/admin/integrations",
        "/api/v1/reports/executive-dashboard",
        "/api/v1/reports/export/executive-summary.csv",
    }
    assert expected.issubset(paths)
