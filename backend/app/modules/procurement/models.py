from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional
from sqlalchemy import (
    BigInteger,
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


class Supplier(TenantBase, TenantMixin):
    __tablename__ = "suppliers"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "supplier_code", name="uq_sup_code"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    supplier_code: Mapped[str] = mapped_column(String(60), nullable=False)
    company_name: Mapped[str] = mapped_column(String(220), nullable=False)
    gstin_tax_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    pan_number: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    bank_details_json: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    payment_terms: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    status: Mapped[str] = mapped_column(Enum("ACTIVE", "ON_HOLD", "INACTIVE"), default="ACTIVE", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)


class PurchaseOrder(TenantBase, TenantMixin):
    __tablename__ = "purchase_orders"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "po_number", name="uq_po_no"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    po_number: Mapped[str] = mapped_column(String(60), nullable=False)
    supplier_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("suppliers.id"), nullable=False)
    order_date: Mapped[date] = mapped_column(Date, nullable=False)
    expected_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    product_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("products.id"), nullable=False)
    qty_ordered: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    qty_received: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    grand_total: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("DRAFT", "PENDING_APPROVAL", "APPROVED", "PARTIAL_RECEIVED", "RECEIVED", "CLOSED", "CANCELLED"),
        default="DRAFT",
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)


class GoodsReceiptNote(TenantBase, TenantMixin):
    __tablename__ = "goods_receipt_notes"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "grn_number", name="uq_grn_no"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    grn_number: Mapped[str] = mapped_column(String(60), nullable=False)
    purchase_order_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("purchase_orders.id"), nullable=False)
    warehouse_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("warehouses.id"), nullable=False)
    received_date: Mapped[date] = mapped_column(Date, nullable=False)
    qty_received: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    qc_status: Mapped[str] = mapped_column(Enum("PENDING", "PASSED", "REJECTED"), default="PASSED", nullable=False)
    status: Mapped[str] = mapped_column(Enum("DRAFT", "POSTED"), default="DRAFT", nullable=False)
    journal_entry_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("journal_entries.id"), nullable=True)


class VendorInvoice(TenantBase, TenantMixin):
    __tablename__ = "vendor_invoices"
    __table_args__ = (UniqueConstraint("tenant_id", "company_id", "bill_number", name="uq_vbill_no"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("companies.id"), nullable=False)
    bill_number: Mapped[str] = mapped_column(String(60), nullable=False)
    supplier_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("suppliers.id"), nullable=False)
    purchase_order_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("purchase_orders.id"), nullable=True)
    grn_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("goods_receipt_notes.id"), nullable=True)
    bill_date: Mapped[date] = mapped_column(Date, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    billed_qty: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    billed_unit_price: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    grand_total: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    paid_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    three_way_match: Mapped[str] = mapped_column(
        Enum("NOT_APPLICABLE", "MATCHED", "MATCH_EXCEPTION", "OVERRIDDEN"),
        default="NOT_APPLICABLE",
        nullable=False,
    )
    status: Mapped[str] = mapped_column(Enum("DRAFT", "POSTED", "PARTIAL_PAID", "PAID", "CANCELLED"), default="DRAFT", nullable=False)
    journal_entry_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("journal_entries.id"), nullable=True)
