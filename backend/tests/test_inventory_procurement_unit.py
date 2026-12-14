from decimal import Decimal
import pytest
from app.core.responses import AppError
from app.main import app
from app.modules.inventory.service import calculate_weighted_avg_cost, check_stock_availability
from app.modules.procurement.service import evaluate_three_way_match


def test_weighted_average_inventory_valuation():
    # Existing 10 units @ 100.00 + Incoming 10 units @ 120.00 -> 110.0000
    avg = calculate_weighted_avg_cost(Decimal("10"), Decimal("100.0000"), Decimal("10"), Decimal("120.0000"))
    assert avg == Decimal("110.0000")

    # Fresh stock when existing is 0
    fresh = calculate_weighted_avg_cost(Decimal("0"), Decimal("0"), Decimal("5"), Decimal("45.2500"))
    assert fresh == Decimal("45.2500")


def test_negative_stock_policy_guard():
    # 10 on hand, 3 reserved -> 7 available
    check_stock_availability(Decimal("10"), Decimal("3"), Decimal("7"), allow_negative_stock=False)

    # Requesting 8 when only 7 available -> blocked
    with pytest.raises(AppError) as exc:
        check_stock_availability(Decimal("10"), Decimal("3"), Decimal("8"), allow_negative_stock=False)
    assert exc.value.code == "INSUFFICIENT_STOCK"

    # Allowed when company explicitly enables allow_negative_stock
    check_stock_availability(Decimal("10"), Decimal("3"), Decimal("8"), allow_negative_stock=True)


def test_three_way_matching_engine():
    # Exact match
    ok = evaluate_three_way_match(
        po_qty=Decimal("100"), grn_qty=Decimal("100"), bill_qty=Decimal("100"),
        po_unit_price=Decimal("50.0000"), bill_unit_price=Decimal("50.0000"),
    )
    assert ok.status == "MATCHED"

    # Within 1% price tolerance (50.40 vs 50.00 = 0.8%) -> MATCHED
    within = evaluate_three_way_match(
        po_qty=Decimal("100"), grn_qty=Decimal("100"), bill_qty=Decimal("100"),
        po_unit_price=Decimal("50.0000"), bill_unit_price=Decimal("50.4000"),
    )
    assert within.status == "MATCHED"

    # Exceeds 1% price tolerance (52.00 vs 50.00 = 4%) -> MATCH_EXCEPTION
    price_exc = evaluate_three_way_match(
        po_qty=Decimal("100"), grn_qty=Decimal("100"), bill_qty=Decimal("100"),
        po_unit_price=Decimal("50.0000"), bill_unit_price=Decimal("52.0000"),
    )
    assert price_exc.status == "MATCH_EXCEPTION"

    # Billed qty > GRN received qty -> MATCH_EXCEPTION
    qty_exc = evaluate_three_way_match(
        po_qty=Decimal("100"), grn_qty=Decimal("80"), bill_qty=Decimal("90"),
        po_unit_price=Decimal("50.0000"), bill_unit_price=Decimal("50.0000"),
    )
    assert qty_exc.status == "MATCH_EXCEPTION"


def test_openapi_registers_month4_inventory_and_procurement_routes():
    paths = set(app.openapi()["paths"].keys())
    expected = {
        "/api/v1/inventory/uoms",
        "/api/v1/inventory/products",
        "/api/v1/inventory/warehouses",
        "/api/v1/inventory/stock-balances",
        "/api/v1/inventory/stock-adjustments",
        "/api/v1/inventory/stock-ledger",
        "/api/v1/inventory/transfers",
        "/api/v1/inventory/transfers/{transfer_id}/dispatch",
        "/api/v1/inventory/transfers/{transfer_id}/receive",
        "/api/v1/inventory/dashboard",
        "/api/v1/procurement/suppliers",
        "/api/v1/procurement/purchase-orders",
        "/api/v1/procurement/purchase-orders/{po_id}/approve",
        "/api/v1/procurement/grns",
        "/api/v1/procurement/grns/{grn_id}/post",
        "/api/v1/procurement/vendor-invoices",
        "/api/v1/procurement/vendor-invoices/{bill_id}/post",
        "/api/v1/procurement/dashboard",
    }
    assert expected.issubset(paths)
