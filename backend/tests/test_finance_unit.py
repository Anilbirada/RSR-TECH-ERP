from decimal import Decimal
import pytest
from app.core.responses import AppError
from app.main import app
from app.modules.finance.service import (
    JournalLineInput,
    calculate_monthly_depreciation,
    validate_double_entry_lines,
)


def test_double_entry_balanced_exact_decimal():
    lines = [
        JournalLineInput(account_id=1, debit_txn=Decimal("1250.5555")),
        JournalLineInput(account_id=2, credit_txn=Decimal("1000.0000")),
        JournalLineInput(account_id=3, credit_txn=Decimal("250.5555")),
    ]
    dr, cr, computed = validate_double_entry_lines(lines)
    assert dr == Decimal("1250.5555")
    assert cr == Decimal("1250.5555")
    assert len(computed) == 3


def test_double_entry_rejects_unbalanced_journal():
    lines = [
        JournalLineInput(account_id=1, debit_txn=Decimal("100.0000")),
        JournalLineInput(account_id=2, credit_txn=Decimal("99.9999")),
    ]
    with pytest.raises(AppError) as exc:
        validate_double_entry_lines(lines)
    assert exc.value.code == "FINANCE_UNBALANCED_JOURNAL"


def test_double_entry_rejects_single_line_and_negative_and_both_sides():
    with pytest.raises(AppError) as e1:
        validate_double_entry_lines([JournalLineInput(account_id=1, debit_txn=Decimal("10"))])
    assert e1.value.code == "FINANCE_MIN_TWO_LINES"

    with pytest.raises(AppError) as e2:
        validate_double_entry_lines([
            JournalLineInput(account_id=1, debit_txn=Decimal("-10")),
            JournalLineInput(account_id=2, credit_txn=Decimal("-10")),
        ])
    assert e2.value.code == "FINANCE_NEGATIVE_AMOUNT"

    with pytest.raises(AppError) as e3:
        validate_double_entry_lines([
            JournalLineInput(account_id=1, debit_txn=Decimal("10"), credit_txn=Decimal("10")),
            JournalLineInput(account_id=2, credit_txn=Decimal("10")),
        ])
    assert e3.value.code == "FINANCE_BOTH_DR_CR"


def test_multi_currency_fx_conversion_precision():
    lines = [
        JournalLineInput(account_id=1, debit_txn=Decimal("100.0000")),
        JournalLineInput(account_id=2, credit_txn=Decimal("100.0000")),
    ]
    dr, cr, _ = validate_double_entry_lines(lines, exchange_rate=Decimal("83.45250000"))
    assert dr == Decimal("8345.2500")
    assert cr == Decimal("8345.2500")


def test_straight_line_and_declining_balance_depreciation():
    sl = calculate_monthly_depreciation(
        acquisition_cost=Decimal("12000.0000"),
        salvage_value=Decimal("0.0000"),
        useful_life_months=60,
        accumulated_dep=Decimal("0.0000"),
        method="STRAIGHT_LINE",
    )
    assert sl == Decimal("200.0000")

    # Never exceeds remaining depreciable base
    capped = calculate_monthly_depreciation(
        acquisition_cost=Decimal("12000.0000"),
        salvage_value=Decimal("1000.0000"),
        useful_life_months=60,
        accumulated_dep=Decimal("10950.0000"),
        method="STRAIGHT_LINE",
    )
    assert capped == Decimal("50.0000")

    db_amt = calculate_monthly_depreciation(
        acquisition_cost=Decimal("12000.0000"),
        salvage_value=Decimal("0.0000"),
        useful_life_months=60,
        accumulated_dep=Decimal("0.0000"),
        method="DECLINING_BALANCE",
    )
    assert db_amt == Decimal("400.0000")


def test_openapi_registers_month3_finance_routes():
    paths = set(app.openapi()["paths"].keys())
    expected = {
        "/api/v1/finance/accounts",
        "/api/v1/finance/accounts/seed-standard-coa",
        "/api/v1/finance/cost-centres",
        "/api/v1/finance/journal-entries",
        "/api/v1/finance/journal-entries/{journal_id}/post",
        "/api/v1/finance/journal-entries/{journal_id}/reverse",
        "/api/v1/finance/bank-accounts",
        "/api/v1/finance/fixed-assets",
        "/api/v1/finance/fixed-assets/{asset_id}/depreciate",
        "/api/v1/finance/budgets",
        "/api/v1/finance/reports/trial-balance",
        "/api/v1/finance/reports/profit-and-loss",
        "/api/v1/finance/reports/balance-sheet",
        "/api/v1/finance/dashboard",
    }
    assert expected.issubset(paths)
