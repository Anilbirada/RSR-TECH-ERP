from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import BigInteger, Boolean, Date, DateTime, Enum, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import TenantBase, TenantMixin, utcnow


class Project(TenantBase, TenantMixin):
    __tablename__ = "projects"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "project_code", name="uq_proj_code"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    project_code: Mapped[str] = mapped_column(String(60), nullable=False)
    name: Mapped[str] = mapped_column(String(220), nullable=False)
    customer_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    cost_centre_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    budget_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    billed_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    health_status: Mapped[str] = mapped_column(Enum("ON_TRACK", "AT_RISK", "CRITICAL"), default="ON_TRACK", nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("PLANNED", "ACTIVE", "ON_HOLD", "COMPLETED", "CANCELLED"), default="ACTIVE", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)


class ProjectTask(TenantBase, TenantMixin):
    __tablename__ = "project_tasks"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    parent_task_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    assignee_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    due_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    estimated_hours: Mapped[Decimal] = mapped_column(Numeric(8, 2), default=Decimal("0.00"), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("TODO", "IN_PROGRESS", "REVIEW", "DONE", "BLOCKED"), default="TODO", nullable=False
    )


class Timesheet(TenantBase, TenantMixin):
    __tablename__ = "timesheets"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    project_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("projects.id"), nullable=False)
    task_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    employee_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("employees.id"), nullable=False)
    work_date: Mapped[date] = mapped_column(Date, nullable=False)
    hours_logged: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    hourly_cost_rate: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("50.0000"), nullable=False)
    is_billable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("DRAFT", "SUBMITTED", "APPROVED", "REJECTED"), default="APPROVED", nullable=False
    )


class ProjectDefect(TenantBase, TenantMixin):
    __tablename__ = "project_defects"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    project_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("projects.id"), nullable=False)
    severity: Mapped[str] = mapped_column(Enum("LOW", "MEDIUM", "HIGH", "CRITICAL"), default="MEDIUM", nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    status: Mapped[str] = mapped_column(Enum("OPEN", "IN_PROGRESS", "RESOLVED"), default="OPEN", nullable=False)
