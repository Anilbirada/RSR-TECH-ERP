from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
from sqlalchemy import (
    BigInteger,
    Boolean,
    CHAR,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    JSON,
    LargeBinary,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import PlatformBase, TimestampMixin, utcnow


class Currency(PlatformBase):
    __tablename__ = "currencies"

    code: Mapped[str] = mapped_column(CHAR(3), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    symbol: Mapped[str] = mapped_column(String(12), nullable=False)
    decimal_places: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class SubscriptionPlan(PlatformBase, TimestampMixin):
    __tablename__ = "subscription_plans"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    billing_cycle: Mapped[str] = mapped_column(Enum("MONTHLY", "ANNUAL"), default="MONTHLY", nullable=False)
    base_price: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    currency_code: Mapped[str] = mapped_column(CHAR(3), ForeignKey("currencies.code"), default="USD", nullable=False)
    max_users: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    max_companies: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    max_storage_gb: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    included_modules: Mapped[Any] = mapped_column(JSON, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Tenant(PlatformBase, TimestampMixin):
    __tablename__ = "tenants"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    public_id: Mapped[str] = mapped_column(CHAR(36), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    industry_type: Mapped[str] = mapped_column(String(80), default="GENERAL", nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("PENDING", "TRIAL", "ACTIVE", "SUSPENDED", "CANCELLED"),
        default="TRIAL",
        nullable=False,
        index=True,
    )
    isolation_mode: Mapped[str] = mapped_column(
        Enum("SHARED_DB", "DEDICATED_DB", "DEDICATED_INSTANCE"),
        default="SHARED_DB",
        nullable=False,
    )
    primary_email: Mapped[str] = mapped_column(String(255), nullable=False)
    primary_phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    country_code: Mapped[str] = mapped_column(CHAR(2), default="US", nullable=False)
    default_currency: Mapped[str] = mapped_column(CHAR(3), default="USD", nullable=False)
    trial_ends_at: Mapped[Optional[datetime]] = mapped_column(DateTime(6), nullable=True)


class TenantDbRoute(PlatformBase):
    __tablename__ = "tenant_db_routes"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    tenant_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("tenants.id"), unique=True, nullable=False)
    db_schema_name: Mapped[str] = mapped_column(String(128), nullable=False)
    encrypted_dsn: Mapped[Optional[bytes]] = mapped_column(LargeBinary(1024), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)


class TenantSubscription(PlatformBase, TimestampMixin):
    __tablename__ = "tenant_subscriptions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    tenant_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("tenants.id"), nullable=False, index=True)
    plan_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("subscription_plans.id"), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("TRIAL", "ACTIVE", "PAST_DUE", "CANCELLED", "EXPIRED"),
        nullable=False,
    )
    starts_at: Mapped[datetime] = mapped_column(DateTime(6), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(6), nullable=False)
    auto_renew: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    custom_limits_json: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)


class DemoRequest(PlatformBase):
    __tablename__ = "demo_requests"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_name: Mapped[str] = mapped_column(String(200), nullable=False)
    contact_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    industry: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    employee_range: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    status: Mapped[str] = mapped_column(
        Enum("NEW", "CONTACTED", "SCHEDULED", "CONVERTED", "DISQUALIFIED"),
        default="NEW",
        nullable=False,
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)


class PlatformUser(PlatformBase):
    __tablename__ = "platform_users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    mfa_secret_enc: Mapped[Optional[bytes]] = mapped_column(LargeBinary(256), nullable=True)
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    role: Mapped[str] = mapped_column(
        Enum("SUPER_ADMIN", "BILLING_ADMIN", "SUPPORT_ADMIN", "AUDITOR"),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(6), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)


class PlatformAuditLog(PlatformBase):
    __tablename__ = "platform_audit_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    platform_user_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    target_tenant_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    details_json: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)
