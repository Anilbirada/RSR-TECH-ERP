from decimal import Decimal
import pytest
from app.core.responses import AppError
from app.main import app
from app.modules.sales.service import calculate_order_totals, check_customer_credit_limit


def test_sales_order_decimal_tax_totals():
    sub, tax, grand = calculate_order_totals(Decimal("12"), Decimal("99.9500"), Decimal("18.0000"))
    assert sub == Decimal("1199.4000")
    assert tax == Decimal("215.8920")
    assert grand == Decimal("1415.2920")


def test_customer_credit_limit_enforcement():
    # Within limit -> allowed
    check_customer_credit_limit(Decimal("50000.0000"), Decimal("20000.0000"), Decimal("30000.0000"))

    # Exceeds limit -> blocked
    with pytest.raises(AppError) as exc:
        check_customer_credit_limit(Decimal("50000.0000"), Decimal("20000.0000"), Decimal("30000.0001"))
    assert exc.value.code == "SALES_CREDIT_LIMIT_EXCEEDED"


def test_openapi_registers_month5_crm_and_sales_routes():
    paths = set(app.openapi()["paths"].keys())
    expected = {
        "/api/v1/crm/leads",
        "/api/v1/crm/leads/{lead_id}/convert",
        "/api/v1/crm/customers",
        "/api/v1/crm/opportunities",
        "/api/v1/crm/tickets",
        "/api/v1/crm/dashboard",
        "/api/v1/sales/orders",
        "/api/v1/sales/orders/{order_id}/confirm",
        "/api/v1/sales/orders/{order_id}/deliver",
        "/api/v1/sales/invoices",
        "/api/v1/sales/invoices/from-order",
        "/api/v1/sales/invoices/{invoice_id}/post",
        "/api/v1/sales/invoices/{invoice_id}/payments",
        "/api/v1/sales/dashboard",
    }
    assert expected.issubset(paths)
