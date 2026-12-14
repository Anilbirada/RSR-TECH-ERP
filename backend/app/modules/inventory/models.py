from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional
from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    JSON,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import TenantBase, TenantMixin, utcnow


class UnitOfMeasurement(TenantBase, TenantMixin):
    __tablename__ = "units_of_measurement"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_uom_code"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(20), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)


class ProductCategory(TenantBase, TenantMixin):
    __tablename__ = "product_categories"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    parent_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("product_categories.id"), nullable=True)
    name: Mapped[str] = mapped_column(String(140), nullable=False)


class Product(TenantBase, TenantMixin):
    __tablename__ = "products"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "sku", name="uq_product_sku"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    sku: Mapped[str] = mapped_column(String(80), nullable=False)
    name: Mapped[str] = mapped_column(String(220), nullable=False)
    product_type: Mapped[str] = mapped_column(Enum("GOODS", "SERVICE"), default="GOODS", nullable=False)
    category_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("product_categories.id"), nullable=True)
    uom_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("units_of_measurement.id"), nullable=False)
    hsn_sac_code: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    brand: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    track_batch: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    track_serial: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    purchase_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    selling_price: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    reorder_level: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    sales_account_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    purchase_account_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    inventory_account_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)


class ProductVariant(TenantBase, TenantMixin):
    __tablename__ = "product_variants"
    __table_args__ = (UniqueConstraint("tenant_id", "variant_sku", name="uq_variant_sku"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("products.id"), nullable=False)
    variant_sku: Mapped[str] = mapped_column(String(100), nullable=False)
    attributes_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    selling_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)


class Warehouse(TenantBase, TenantMixin):
    __tablename__ = "warehouses"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "code", name="uq_wh_code"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    branch_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("branches.id"), nullable=True)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    address_json: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class StockBatch(TenantBase, TenantMixin):
    __tablename__ = "stock_batches"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "product_id", "batch_number", name="uq_batch"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("products.id"), nullable=False)
    batch_number: Mapped[str] = mapped_column(String(80), nullable=False)
    mfg_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)


class StockBalance(TenantBase, TenantMixin):
    __tablename__ = "stock_balances"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "company_id", "warehouse_id", "product_id", "variant_id", "batch_id",
            name="uq_stock_bal",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    warehouse_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("warehouses.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("products.id"), nullable=False)
    variant_id: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    batch_id: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    qty_on_hand: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    qty_reserved: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    avg_unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, onupdate=utcnow, nullable=False)


class StockLedgerEntry(TenantBase, TenantMixin):
    __tablename__ = "stock_ledger_entries"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    warehouse_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("warehouses.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("products.id"), nullable=False)
    variant_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    batch_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    movement_type: Mapped[str] = mapped_column(
        Enum("RECEIPT", "ISSUE", "TRANSFER_OUT", "TRANSFER_IN", "ADJUSTMENT", "PROD_CONSUME", "PROD_RECEIPT"),
        nullable=False,
    )
    source_doc_type: Mapped[str] = mapped_column(String(60), nullable=False)
    source_doc_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    qty_change: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    value_change: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    running_qty: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    journal_entry_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    posting_time: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)


class StockReservation(TenantBase, TenantMixin):
    __tablename__ = "stock_reservations"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    warehouse_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("warehouses.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("products.id"), nullable=False)
    source_doc_type: Mapped[str] = mapped_column(String(60), nullable=False)
    source_doc_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    qty_reserved: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    status: Mapped[str] = mapped_column(Enum("ACTIVE", "CONSUMED", "RELEASED"), default="ACTIVE", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)


class StockTransfer(TenantBase, TenantMixin):
    __tablename__ = "stock_transfers"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "transfer_number", name="uq_transfer_no"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    transfer_number: Mapped[str] = mapped_column(String(60), nullable=False)
    source_warehouse_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("warehouses.id"), nullable=False)
    dest_warehouse_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("warehouses.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("products.id"), nullable=False)
    qty: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    status: Mapped[str] = mapped_column(Enum("DRAFT", "DISPATCHED", "RECEIVED", "CANCELLED"), default="DRAFT", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)
