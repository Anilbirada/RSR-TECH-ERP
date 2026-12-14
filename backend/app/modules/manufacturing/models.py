from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import BigInteger, Boolean, Date, DateTime, Enum, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import TenantBase, TenantMixin, utcnow


class WorkCentre(TenantBase, TenantMixin):
    __tablename__ = "work_centres"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "code", name="uq_wc_code"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    hourly_cost_rate: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    capacity_per_day: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("8.00"), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class BillOfMaterial(TenantBase, TenantMixin):
    __tablename__ = "bills_of_material"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "bom_code", name="uq_bom_code"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    bom_code: Mapped[str] = mapped_column(String(60), nullable=False)
    finished_product_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("products.id"), nullable=False)
    output_qty: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("1.0000"), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class BomLine(TenantBase, TenantMixin):
    __tablename__ = "bom_lines"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    bom_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("bills_of_material.id", ondelete="CASCADE"), nullable=False)
    component_product_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("products.id"), nullable=False)
    qty_required: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    scrap_pct: Mapped[Decimal] = mapped_column(Numeric(6, 2), default=Decimal("0.00"), nullable=False)


class ProductionOrder(TenantBase, TenantMixin):
    __tablename__ = "production_orders"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "order_number", name="uq_prod_order_no"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    order_number: Mapped[str] = mapped_column(String(60), nullable=False)
    bom_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("bills_of_material.id"), nullable=False)
    warehouse_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("warehouses.id"), nullable=False)
    planned_qty: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    produced_qty: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    scrap_qty: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    planned_start: Mapped[date] = mapped_column(Date, nullable=False)
    planned_end: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("PLANNED", "MATERIAL_BLOCKED", "IN_PROGRESS", "QC_PENDING", "COMPLETED", "CANCELLED"),
        default="PLANNED",
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)


class ProductionException(TenantBase, TenantMixin):
    __tablename__ = "production_exceptions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    production_order_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("production_orders.id"), nullable=True)
    severity: Mapped[str] = mapped_column(Enum("LOW", "MEDIUM", "HIGH", "CRITICAL"), nullable=False)
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    owner_user_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    status: Mapped[str] = mapped_column(Enum("OPEN", "IN_PROGRESS", "RESOLVED"), default="OPEN", nullable=False)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(6), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)
