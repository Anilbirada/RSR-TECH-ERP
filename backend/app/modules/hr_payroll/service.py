"""HR & Payroll Engine with Double-Entry Finance GL Integration (M02 — Workflow E)."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Dict, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.responses import AppError
from app.modules.finance.models import Account
from app.modules.finance.service import FinancePostingService, JournalLineInput
from app.modules.hr_payroll.models import AttendanceLog, Employee, LeaveApplication, PayrollRun, Payslip
from app.modules.inventory.service import ZERO, q4


@dataclass
class PayslipCalculation:
    base_salary: Decimal
    allowances: Decimal
    overtime_pay: Decimal
    lop_deduction: Decimal
    gross_pay: Decimal
    tax_deduction: Decimal
    total_deductions: Decimal
    net_pay: Decimal


def calculate_employee_payslip(
    base_salary: Decimal,
    allowances: Decimal,
    tax_deduction_pct: Decimal,
    lop_days: Decimal = ZERO,
    overtime_mins: int = 0,
    working_days: int = 30,
) -> PayslipCalculation:
    """Pure DECIMAL(18,4) payroll calculator."""
    base = q4(Decimal(base_salary))
    allow = q4(Decimal(allowances))
    daily_rate = q4((base + allow) / Decimal(working_days)) if working_days > 0 else ZERO
    hourly_rate = q4(daily_rate / Decimal("8"))
    ot_pay = q4((Decimal(overtime_mins) / Decimal("60")) * hourly_rate * Decimal("1.5")) if overtime_mins > 0 else ZERO
    lop_ded = q4(Decimal(lop_days) * daily_rate) if lop_days > ZERO else ZERO
    gross = max(ZERO, q4(base + allow + ot_pay - lop_ded))
    tax_ded = q4(gross * (Decimal(tax_deduction_pct) / Decimal("100")))
    net = max(ZERO, q4(gross - tax_ded))
    return PayslipCalculation(
        base_salary=base,
        allowances=allow,
        overtime_pay=ot_pay,
        lop_deduction=lop_ded,
        gross_pay=gross,
        tax_deduction=tax_ded,
        total_deductions=tax_ded,
        net_pay=net,
    )


class HrPayrollService:
    @staticmethod
    def _find_acc(db: Session, company_id: int, code: str) -> Optional[int]:
        acc = db.scalar(select(Account).where(Account.company_id == company_id, Account.code == code, Account.is_active == True))  # noqa: E712
        return acc.id if acc else None

    @classmethod
    def prepare_payroll_run(cls, db: Session, tenant_id: int, company_id: int, payroll_month: str) -> PayrollRun:
        existing = db.scalar(
            select(PayrollRun).where(PayrollRun.company_id == company_id, PayrollRun.payroll_month == payroll_month)
        )
        if existing:
            raise AppError("PAYROLL_ALREADY_EXISTS", f"Payroll run for {payroll_month} already exists.", status_code=409)

        year, month = int(payroll_month[:4]), int(payroll_month[5:7])
        month_start = date(year, month, 1)
        month_end = date(year + (1 if month == 12 else 0), 1 if month == 12 else month + 1, 1)

        employees = list(
            db.scalars(
                select(Employee).where(Employee.company_id == company_id, Employee.employment_status == "ACTIVE")
            )
        )
        if not employees:
            raise AppError("PAYROLL_NO_EMPLOYEES", "No active employees found for payroll preparation.", status_code=422)

        run = PayrollRun(
            tenant_id=tenant_id,
            company_id=company_id,
            payroll_month=payroll_month,
            status="DRAFT",
        )
        db.add(run)
        db.flush()

        tot_gross = tot_ded = tot_net = ZERO
        for emp in employees:
            att_rows = list(
                db.scalars(
                    select(AttendanceLog).where(
                        AttendanceLog.company_id == company_id,
                        AttendanceLog.employee_id == emp.id,
                        AttendanceLog.attendance_date >= month_start,
                        AttendanceLog.attendance_date < month_end,
                    )
                )
            )
            ot_mins = sum(a.overtime_mins for a in att_rows)

            lop_leaves = list(
                db.scalars(
                    select(LeaveApplication).where(
                        LeaveApplication.company_id == company_id,
                        LeaveApplication.employee_id == emp.id,
                        LeaveApplication.status == "APPROVED",
                        LeaveApplication.is_unpaid_lop == True,  # noqa: E712
                        LeaveApplication.start_date >= month_start,
                        LeaveApplication.start_date < month_end,
                    )
                )
            )
            lop_days = sum((l.total_days for l in lop_leaves), ZERO)

            calc = calculate_employee_payslip(
                base_salary=emp.base_salary,
                allowances=emp.allowances,
                tax_deduction_pct=emp.tax_deduction_pct,
                lop_days=lop_days,
                overtime_mins=ot_mins,
            )
            db.add(
                Payslip(
                    tenant_id=tenant_id,
                    company_id=company_id,
                    payroll_run_id=run.id,
                    employee_id=emp.id,
                    gross_pay=calc.gross_pay,
                    total_deductions=calc.total_deductions,
                    net_pay=calc.net_pay,
                    breakdown_json={
                        "base_salary": f"{calc.base_salary:.4f}",
                        "allowances": f"{calc.allowances:.4f}",
                        "overtime_pay": f"{calc.overtime_pay:.4f}",
                        "lop_deduction": f"{calc.lop_deduction:.4f}",
                        "tax_deduction": f"{calc.tax_deduction:.4f}",
                    },
                )
            )
            tot_gross += calc.gross_pay
            tot_ded += calc.total_deductions
            tot_net += calc.net_pay

        run.total_gross = q4(tot_gross)
        run.total_deductions = q4(tot_ded)
        run.total_net = q4(tot_net)
        db.flush()
        return run

    @classmethod
    def approve_and_post_payroll(
        cls,
        db: Session,
        tenant_id: int,
        company_id: int,
        run_id: int,
        posting_date: date,
        actor_user_id: int,
        request=None,
    ) -> PayrollRun:
        run = db.scalar(select(PayrollRun).where(PayrollRun.id == run_id, PayrollRun.company_id == company_id))
        if not run or run.status != "DRAFT":
            raise AppError("PAYROLL_INVALID_STATE", "Only DRAFT payroll runs can be approved and posted.", status_code=409)

        sal_exp = cls._find_acc(db, company_id, "5100")
        tax_pay = cls._find_acc(db, company_id, "2200")
        sal_pay = cls._find_acc(db, company_id, "2300")
        if sal_exp and sal_pay and run.total_gross > ZERO:
            lines = [
                JournalLineInput(account_id=sal_exp, debit_txn=run.total_gross, line_memo=f"Payroll {run.payroll_month} Gross Expense"),
                JournalLineInput(account_id=sal_pay, credit_txn=run.total_net, line_memo=f"Payroll {run.payroll_month} Net Payable"),
            ]
            if run.total_deductions > ZERO and tax_pay:
                lines.append(JournalLineInput(account_id=tax_pay, credit_txn=run.total_deductions, line_memo=f"Payroll {run.payroll_month} Tax Withholding"))
            elif run.total_deductions > ZERO:
                lines[1].credit_txn = run.total_gross

            je = FinancePostingService.create_journal(
                db=db,
                tenant_id=tenant_id,
                company_id=company_id,
                posting_date=posting_date,
                lines=lines,
                actor_user_id=actor_user_id,
                narration=f"Monthly Payroll Posting {run.payroll_month}",
                source_module="HR_PAYROLL",
                source_doc_type="PAYROLL_RUN",
                source_doc_id=run.id,
                auto_post=True,
                request=request,
            )
            run.journal_entry_id = je.id

        run.status = "POSTED"
        return run
