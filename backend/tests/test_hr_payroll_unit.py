from decimal import Decimal
from app.main import app
from app.modules.hr_payroll.service import calculate_employee_payslip


def test_payroll_standard_lop_and_overtime_precision():
    # Base 4800 + Allowances 1200 = 6000 / 30 days = 200/day, 25/hr
    # 2 days LOP = -400; 4 hrs (240 mins) OT @ 1.5x = +150 -> Gross = 5750.0000
    # 10% tax = 575.0000 -> Net = 5175.0000
    calc = calculate_employee_payslip(
        base_salary=Decimal("4800.0000"),
        allowances=Decimal("1200.0000"),
        tax_deduction_pct=Decimal("10.0000"),
        lop_days=Decimal("2.00"),
        overtime_mins=240,
        working_days=30,
    )
    assert calc.lop_deduction == Decimal("400.0000")
    assert calc.overtime_pay == Decimal("150.0000")
    assert calc.gross_pay == Decimal("5750.0000")
    assert calc.tax_deduction == Decimal("575.0000")
    assert calc.net_pay == Decimal("5175.0000")


def test_openapi_registers_month6_hr_payroll_routes():
    paths = set(app.openapi()["paths"].keys())
    expected = {
        "/api/v1/hr/employees",
        "/api/v1/hr/attendance",
        "/api/v1/hr/attendance/clock",
        "/api/v1/hr/leaves",
        "/api/v1/hr/leaves/{leave_id}/approve",
        "/api/v1/hr/payroll-runs",
        "/api/v1/hr/payroll-runs/prepare",
        "/api/v1/hr/payroll-runs/{run_id}/post",
        "/api/v1/hr/dashboard",
    }
    assert expected.issubset(paths)
