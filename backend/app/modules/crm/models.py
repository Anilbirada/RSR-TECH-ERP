from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import (
    BigInteger,
    Boolean,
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


class Customer(TenantBase, TenantMixin):
    __tablename__ = "customers"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "customer_code", name="uq_cust_code"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    customer_code: Mapped[str] = mapped_column(String(60), nullable=False)
    customer_type: Mapped[str] = mapped_column(Enum("INDIVIDUAL", "CORPORATE"), default="CORPORATE", nullable=False)
    name: Mapped[str] = mapped_column(String(220), nullable=False)
    tax_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    credit_limit: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    payment_terms: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)


class CrmLead(TenantBase, TenantMixin):
    __tablename__ = "crm_leads"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    lead_code: Mapped[str] = mapped_column(String(60), nullable=False)
    full_name: Mapped[str] = mapped_column(String(180), nullable=False)
    company_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    source: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("NEW", "CONTACTED", "QUALIFIED", "CONVERTED", "LOST"), default="NEW", nullable=False
    )
    assigned_to: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    converted_customer_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("customers.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)


class CrmOpportunity(TenantBase, TenantMixin):
    __tablename__ = "crm_opportunities"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    customer_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("customers.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    stage: Mapped[str] = mapped_column(String(60), default="DISCOVERY", nullable=False)
    expected_value: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    probability_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("10.00"), nullable=False)
    expected_close: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    owner_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    status: Mapped[str] = mapped_column(Enum("OPEN", "WON", "LOST"), default="OPEN", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)


class SupportTicket(TenantBase, TenantMixin):
    __tablename__ = "support_tickets"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "ticket_number", name="uq_ticket_no"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    ticket_number: Mapped[str] = mapped_column(String(60), nullable=False)
    customer_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("customers.id"), nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    priority: Mapped[str] = mapped_column(Enum("LOW", "MEDIUM", "HIGH", "CRITICAL"), default="MEDIUM", nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("OPEN", "IN_PROGRESS", "ESCALATED", "RESOLVED", "CLOSED"), default="OPEN", nullable=False
    )
    sla_due_at: Mapped[Optional[datetime]] = mapped_column(DateTime(6), nullable=True)
    assigned_to: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)
