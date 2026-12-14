from decimal import Decimal
from app.main import app
from app.modules.manufacturing.service import calculate_mrp_requirements, calculate_yield_pct
from app.modules.projects.router import calculate_project_profitability


def test_mrp_explosion_with_scrap_and_shortage():
    bom_lines = [
        {"component_product_id": 10, "qty_required": Decimal("2.0000"), "scrap_pct": Decimal("5.00")},
        {"component_product_id": 20, "qty_required": Decimal("4.0000"), "scrap_pct": Decimal("0.00")},
    ]
    reqs = calculate_mrp_requirements(
        bom_lines=bom_lines,
        bom_output_qty=Decimal("1.0000"),
        planned_qty=Decimal("10.0000"),
        available_by_product={10: Decimal("15.0000"), 20: Decimal("50.0000")},
    )
    # Component 10: 2 * 10 * 1.05 = 21.0000 required; 15 available -> 6.0000 shortage
    assert reqs[0].required_qty == Decimal("21.0000")
    assert reqs[0].shortage_qty == Decimal("6.0000")
    # Component 20: 40 required; 50 available -> 0 shortage
    assert reqs[1].required_qty == Decimal("40.0000")
    assert reqs[1].shortage_qty == Decimal("0.0000")


def test_production_yield_and_project_profitability():
    assert calculate_yield_pct(Decimal("95"), Decimal("5")) == Decimal("95.00")

    prof = calculate_project_profitability(
        budget=Decimal("100000.0000"),
        billed_revenue=Decimal("120000.0000"),
        labour_cost=Decimal("60000.0000"),
        expense_cost=Decimal("12000.0000"),
    )
    assert prof["total_cost"] == Decimal("72000.0000")
    assert prof["gross_profit"] == Decimal("48000.0000")
    assert prof["margin_pct"] == Decimal("40.00")
    assert prof["budget_consumed_pct"] == Decimal("72.00")


def test_openapi_registers_month7_manufacturing_and_project_routes():
    paths = set(app.openapi()["paths"].keys())
    expected = {
        "/api/v1/manufacturing/work-centres",
        "/api/v1/manufacturing/boms",
        "/api/v1/manufacturing/orders",
        "/api/v1/manufacturing/orders/{order_id}/release",
        "/api/v1/manufacturing/orders/{order_id}/complete",
        "/api/v1/manufacturing/exceptions",
        "/api/v1/manufacturing/dashboard",
        "/api/v1/projects",
        "/api/v1/projects/tasks",
        "/api/v1/projects/timesheets",
        "/api/v1/projects/defects",
        "/api/v1/projects/dashboard",
    }
    assert expected.issubset(paths)
