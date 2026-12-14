from datetime import date, datetime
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
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import TenantBase, TenantMixin, TimestampMixin, utcnow


class Organisation(TenantBase, TenantMixin, TimestampMixin):
    __tablename__ = "organisations"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_org_code"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Company(TenantBase, TenantMixin, TimestampMixin):
    __tablename__ = "companies"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_company_code"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    organisation_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("organisations.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    legal_name: Mapped[str] = mapped_column(String(220), nullable=False)
    trade_name: Mapped[Optional[str]] = mapped_column(String(220), nullable=True)
    tax_registration_no: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    base_currency: Mapped[str] = mapped_column(CHAR(3), default="USD", nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), default="UTC", nullable=False)
    allow_negative_stock: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    inventory_valuation: Mapped[str] = mapped_column(
        Enum("WEIGHTED_AVG", "FIFO"),
        default="WEIGHTED_AVG",
        nullable=False,
    )
    settings_json: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)


class Branch(TenantBase, TenantMixin):
    __tablename__ = "branches"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "code", name="uq_branch_code"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    address_json: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    is_headquarters: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)


class BusinessUnit(TenantBase, TenantMixin):
    __tablename__ = "business_units"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "code", name="uq_bu_code"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Department(TenantBase, TenantMixin):
    __tablename__ = "departments"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "code", name="uq_dept_code"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    parent_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("departments.id"), nullable=True)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class FiscalYear(TenantBase, TenantMixin):
    __tablename__ = "fiscal_years"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "name", name="uq_fy_name"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(60), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(Enum("OPEN", "CLOSED"), default="OPEN", nullable=False)


class FinancialPeriod(TenantBase, TenantMixin):
    __tablename__ = "financial_periods"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    fiscal_year_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("fiscal_years.id"), nullable=False)
    period_name: Mapped[str] = mapped_column(String(40), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(Enum("OPEN", "CLOSED", "LOCKED"), default="OPEN", nullable=False)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(6), nullable=True)
