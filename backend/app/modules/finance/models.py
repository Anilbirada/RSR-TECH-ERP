from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import (
    BigInteger,
    Boolean,
    CHAR,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import TenantBase, TenantMixin, utcnow


class Account(TenantBase, TenantMixin):
    __tablename__ = "accounts"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "code", name="uq_acc_code"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    parent_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("accounts.id"), nullable=True)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    account_type: Mapped[str] = mapped_column(
        Enum("ASSET", "LIABILITY", "EQUITY", "REVENUE", "EXPENSE"),
        nullable=False,
    )
    is_group: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_control_account: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    currency_code: Mapped[str] = mapped_column(CHAR(3), default="USD", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class CostCentre(TenantBase, TenantMixin):
    __tablename__ = "cost_centres"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "code", name="uq_cc_code"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class JournalEntry(TenantBase, TenantMixin):
    __tablename__ = "journal_entries"
    __table_args__ = (
        UniqueConstraint("tenant_id", "company_id", "entry_number", name="uq_je_number"),
        UniqueConstraint("tenant_id", "company_id", "idempotency_key", name="uq_je_idemp"),
        CheckConstraint(
            "status <> 'POSTED' OR (total_debit = total_credit AND total_debit > 0)",
            name="chk_je_balanced",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    financial_period_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("financial_periods.id"), nullable=False)
    entry_number: Mapped[str] = mapped_column(String(60), nullable=False)
    posting_date: Mapped[date] = mapped_column(Date, nullable=False)
    source_module: Mapped[str] = mapped_column(String(40), default="FINANCE", nullable=False)
    source_doc_type: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    source_doc_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    currency_code: Mapped[str] = mapped_column(CHAR(3), default="USD", nullable=False)
    exchange_rate: Mapped[Decimal] = mapped_column(Numeric(18, 8), default=Decimal("1.00000000"), nullable=False)
    total_debit: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    total_credit: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    status: Mapped[str] = mapped_column(Enum("DRAFT", "POSTED", "REVERSED"), default="DRAFT", nullable=False)
    reversed_entry_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("journal_entries.id"), nullable=True)
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    narration: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    posted_by: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    posted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(6), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)


class JournalEntryLine(TenantBase, TenantMixin):
    __tablename__ = "journal_entry_lines"
    __table_args__ = (
        CheckConstraint(
            "debit_base >= 0 AND credit_base >= 0 AND NOT (debit_base > 0 AND credit_base > 0)",
            name="chk_jel_nonneg",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    journal_entry_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("journal_entries.id"), nullable=False, index=True)
    account_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("accounts.id"), nullable=False, index=True)
    cost_centre_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("cost_centres.id"), nullable=True)
    party_type: Mapped[Optional[str]] = mapped_column(Enum("CUSTOMER", "SUPPLIER", "EMPLOYEE"), nullable=True)
    party_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    debit_base: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    credit_base: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    debit_txn: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    credit_txn: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    line_memo: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)


class BankAccount(TenantBase, TenantMixin):
    __tablename__ = "bank_accounts"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    gl_account_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("accounts.id"), nullable=False)
    bank_name: Mapped[str] = mapped_column(String(160), nullable=False)
    account_number_mask: Mapped[str] = mapped_column(String(40), nullable=False)
    ifsc_swift_code: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    currency_code: Mapped[str] = mapped_column(CHAR(3), default="USD", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class FixedAsset(TenantBase, TenantMixin):
    __tablename__ = "fixed_assets"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "asset_code", name="uq_asset_code"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    asset_code: Mapped[str] = mapped_column(String(60), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    category_name: Mapped[str] = mapped_column(String(100), nullable=False)
    acquisition_date: Mapped[date] = mapped_column(Date, nullable=False)
    acquisition_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    salvage_value: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    useful_life_months: Mapped[int] = mapped_column(Integer, nullable=False)
    depreciation_method: Mapped[str] = mapped_column(
        Enum("STRAIGHT_LINE", "DECLINING_BALANCE"),
        default="STRAIGHT_LINE",
        nullable=False,
    )
    accumulated_dep: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    asset_account_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("accounts.id"), nullable=True)
    dep_expense_account_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("accounts.id"), nullable=True)
    accum_dep_account_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("accounts.id"), nullable=True)
    status: Mapped[str] = mapped_column(Enum("ACTIVE", "DISPOSED", "WRITTEN_OFF"), default="ACTIVE", nullable=False)


class Budget(TenantBase, TenantMixin):
    __tablename__ = "budgets"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    fiscal_year_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("fiscal_years.id"), nullable=False)
    cost_centre_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("cost_centres.id"), nullable=True)
    account_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("accounts.id"), nullable=False)
    budget_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    status: Mapped[str] = mapped_column(Enum("DRAFT", "APPROVED"), default="DRAFT", nullable=False)
