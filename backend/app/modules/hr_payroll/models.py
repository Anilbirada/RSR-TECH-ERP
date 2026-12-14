from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional
from sqlalchemy import (
    BigInteger,
    Boolean,
    CHAR,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import TenantBase, TenantMixin, utcnow


class Employee(TenantBase, TenantMixin):
    __tablename__ = "employees"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "employee_code", name="uq_emp_code"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    user_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    employee_code: Mapped[str] = mapped_column(String(50), nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    department_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("departments.id"), nullable=True)
    designation: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    manager_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("employees.id"), nullable=True)
    date_of_joining: Mapped[date] = mapped_column(Date, nullable=False)
    base_salary: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    allowances: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    tax_deduction_pct: Mapped[Decimal] = mapped_column(Numeric(7, 4), default=Decimal("10.0000"), nullable=False)
    employment_status: Mapped[str] = mapped_column(
        Enum("ACTIVE", "ON_NOTICE", "RESIGNED", "TERMINATED"), default="ACTIVE", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)


class AttendanceLog(TenantBase, TenantMixin):
    __tablename__ = "attendance_logs"
    __table_args__ = (
        UniqueConstraint("tenant_id", "company_id", "employee_id", "attendance_date", name="uq_att_emp_date"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    employee_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("employees.id"), nullable=False)
    attendance_date: Mapped[date] = mapped_column(Date, nullable=False)
    clock_in: Mapped[Optional[datetime]] = mapped_column(DateTime(6), nullable=True)
    clock_out: Mapped[Optional[datetime]] = mapped_column(DateTime(6), nullable=True)
    work_mode: Mapped[str] = mapped_column(Enum("OFFICE", "WFH", "FIELD", "BIOMETRIC"), default="OFFICE", nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("PRESENT", "ABSENT", "HALF_DAY", "ON_LEAVE", "LATE"), default="PRESENT", nullable=False
    )
    overtime_mins: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class LeaveApplication(TenantBase, TenantMixin):
    __tablename__ = "leave_applications"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    employee_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("employees.id"), nullable=False)
    leave_type_code: Mapped[str] = mapped_column(String(40), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    total_days: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    is_unpaid_lop: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(Enum("PENDING", "APPROVED", "REJECTED", "CANCELLED"), default="PENDING", nullable=False)
    approved_by: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)


class PayrollRun(TenantBase, TenantMixin):
    __tablename__ = "payroll_runs"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "payroll_month", name="uq_payroll_month"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    payroll_month: Mapped[str] = mapped_column(CHAR(7), nullable=False)  # YYYY-MM
    total_gross: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    total_deductions: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    total_net: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    status: Mapped[str] = mapped_column(Enum("DRAFT", "APPROVED", "POSTED", "PAID"), default="DRAFT", nullable=False)
    journal_entry_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("journal_entries.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)


class Payslip(TenantBase, TenantMixin):
    __tablename__ = "payslips"
    __table_args__ = (UniqueConstraint("payroll_run_id", "employee_id", name="uq_payslip_emp"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    payroll_run_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("payroll_runs.id"), nullable=False)
    employee_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("employees.id"), nullable=False)
    gross_pay: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    total_deductions: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    net_pay: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    breakdown_json: Mapped[Any] = mapped_column(JSON, nullable=False)
