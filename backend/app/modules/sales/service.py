"""Order-to-Cash Sales Service integrating CRM, Inventory & Finance GL (M05)."""
from datetime import date
from decimal import Decimal
from typing import Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.responses import AppError
from app.modules.crm.models import Customer
from app.modules.finance.models import Account
from app.modules.finance.service import FinancePostingService, JournalLineInput
from app.modules.inventory.models import StockBalance, StockReservation
from app.modules.inventory.service import InventoryLedgerService, ZERO, q4
from app.modules.sales.models import CustomerPayment, DeliveryNote, SalesInvoice, SalesOrder


def calculate_order_totals(qty: Decimal, unit_price: Decimal, tax_rate_pct: Decimal) -> Tuple[Decimal, Decimal, Decimal]:
    subtotal = q4(Decimal(qty) * Decimal(unit_price))
    tax_total = q4(subtotal * (Decimal(tax_rate_pct) / Decimal("100")))
    grand_total = q4(subtotal + tax_total)
    return subtotal, tax_total, grand_total


def check_customer_credit_limit(credit_limit: Decimal, outstanding_ar: Decimal, new_order_total: Decimal) -> None:
    if credit_limit > ZERO and q4(outstanding_ar + new_order_total) > credit_limit:
        raise AppError(
            "SALES_CREDIT_LIMIT_EXCEEDED",
            f"Customer credit limit exceeded: limit={credit_limit:.4f}, exposure={q4(outstanding_ar + new_order_total):.4f}.",
            status_code=422,
        )


class SalesOrderToCashService:
    @staticmethod
    def _find_acc(db: Session, company_id: int, code: str) -> Optional[int]:
        acc = db.scalar(select(Account).where(Account.company_id == company_id, Account.code == code, Account.is_active == True))  # noqa: E712
        return acc.id if acc else None

    @classmethod
    def confirm_sales_order(cls, db: Session, tenant_id: int, company_id: int, order_id: int) -> SalesOrder:
        so = db.scalar(select(SalesOrder).where(SalesOrder.id == order_id, SalesOrder.company_id == company_id))
        if not so or so.status != "DRAFT":
            raise AppError("SO_INVALID_STATE", "Only DRAFT sales orders can be confirmed.", status_code=409)

        cust = db.scalar(select(Customer).where(Customer.id == so.customer_id))
        if cust and cust.credit_limit > ZERO:
            open_invs = list(
                db.scalars(
                    select(SalesInvoice).where(
                        SalesInvoice.company_id == company_id,
                        SalesInvoice.customer_id == cust.id,
                        SalesInvoice.status.in_(["POSTED", "PARTIAL_PAID"]),
                    )
                )
            )
            outstanding = sum((q4(i.grand_total - i.paid_amount) for i in open_invs), ZERO)
            check_customer_credit_limit(cust.credit_limit, outstanding, so.grand_total)

        InventoryLedgerService.reserve_stock(
            db=db,
            tenant_id=tenant_id,
            company_id=company_id,
            warehouse_id=so.warehouse_id,
            product_id=so.product_id,
            qty=so.qty_ordered,
            source_doc_type="SALES_ORDER",
            source_doc_id=so.id,
        )
        so.status = "CONFIRMED"
        return so

    @classmethod
    def deliver_sales_order(
        cls,
        db: Session,
        tenant_id: int,
        company_id: int,
        order_id: int,
        delivery_date: date,
        qty_to_deliver: Decimal,
        actor_user_id: int,
        request=None,
    ) -> DeliveryNote:
        so = db.scalar(select(SalesOrder).where(SalesOrder.id == order_id, SalesOrder.company_id == company_id))
        if not so or so.status not in ("CONFIRMED", "PARTIAL_DELIVERED"):
            raise AppError("SO_INVALID_STATE", "Sales order must be CONFIRMED before delivery.", status_code=409)

        remaining = q4(so.qty_ordered - so.qty_delivered)
        del_qty = q4(Decimal(qty_to_deliver))
        if del_qty <= ZERO or del_qty > remaining:
            raise AppError("DELIVERY_INVALID_QTY", f"Delivery qty must be between 0 and remaining ({remaining:.4f}).", status_code=422)

        # Release active reservation proportionally before stock issue
        res = db.scalar(
            select(StockReservation).where(
                StockReservation.company_id == company_id,
                StockReservation.source_doc_type == "SALES_ORDER",
                StockReservation.source_doc_id == so.id,
                StockReservation.status == "ACTIVE",
            )
        )
        bal = db.scalar(
            select(StockBalance)
            .where(
                StockBalance.company_id == company_id,
                StockBalance.warehouse_id == so.warehouse_id,
                StockBalance.product_id == so.product_id,
            )
            .with_for_update()
        )
        if res and bal:
            release_qty = min(del_qty, bal.qty_reserved)
            bal.qty_reserved = q4(bal.qty_reserved - release_qty)
            if q4(so.qty_delivered + del_qty) >= so.qty_ordered:
                res.status = "CONSUMED"

        sle = InventoryLedgerService.record_movement(
            db=db,
            tenant_id=tenant_id,
            company_id=company_id,
            warehouse_id=so.warehouse_id,
            product_id=so.product_id,
            movement_type="ISSUE",
            qty_change=-del_qty,
            source_doc_type="DELIVERY_NOTE",
            source_doc_id=so.id,
            actor_user_id=actor_user_id,
            request=request,
        )
        cogs = abs(sle.value_change)

        je_id = None
        cogs_acc = cls._find_acc(db, company_id, "5000")
        inv_acc = cls._find_acc(db, company_id, "1200")
        if cogs_acc and inv_acc and cogs > ZERO:
            je = FinancePostingService.create_journal(
                db=db,
                tenant_id=tenant_id,
                company_id=company_id,
                posting_date=delivery_date,
                lines=[
                    JournalLineInput(account_id=cogs_acc, debit_txn=cogs, line_memo=f"COGS for {so.order_number}"),
                    JournalLineInput(account_id=inv_acc, credit_txn=cogs, line_memo=f"Inventory issue for {so.order_number}"),
                ],
                actor_user_id=actor_user_id,
                narration=f"Delivery COGS for Sales Order {so.order_number}",
                source_module="SALES",
                source_doc_type="DELIVERY_NOTE",
                source_doc_id=so.id,
                auto_post=True,
                request=request,
            )
            je_id = je.id
            sle.journal_entry_id = je_id

        cnt = db.scalar(select(func.count(DeliveryNote.id)).where(DeliveryNote.company_id == company_id)) or 0
        dn = DeliveryNote(
            tenant_id=tenant_id,
            company_id=company_id,
            delivery_number=f"DN-{delivery_date.year}-{cnt + 1:06d}",
            sales_order_id=so.id,
            warehouse_id=so.warehouse_id,
            delivery_date=delivery_date,
            qty_delivered=del_qty,
            cogs_amount=cogs,
            journal_entry_id=je_id,
            status="POSTED",
        )
        db.add(dn)
        so.qty_delivered = q4(so.qty_delivered + del_qty)
        so.status = "DELIVERED" if so.qty_delivered >= so.qty_ordered else "PARTIAL_DELIVERED"
        db.flush()
        return dn

    @classmethod
    def post_sales_invoice(cls, db: Session, tenant_id: int, company_id: int, invoice_id: int, actor_user_id: int, request=None) -> SalesInvoice:
        inv = db.scalar(select(SalesInvoice).where(SalesInvoice.id == invoice_id, SalesInvoice.company_id == company_id))
        if not inv or inv.status != "DRAFT":
            raise AppError("INVOICE_INVALID_STATE", "Only DRAFT invoices can be posted.", status_code=409)

        ar_acc = cls._find_acc(db, company_id, "1100")
        rev_acc = cls._find_acc(db, company_id, "4000")
        tax_acc = cls._find_acc(db, company_id, "2200")
        if ar_acc and rev_acc and inv.grand_total > ZERO:
            lines = [
                JournalLineInput(account_id=ar_acc, debit_txn=inv.grand_total, party_type="CUSTOMER", party_id=inv.customer_id, line_memo=f"AR {inv.invoice_number}"),
                JournalLineInput(account_id=rev_acc, credit_txn=inv.subtotal, line_memo=f"Revenue {inv.invoice_number}"),
            ]
            if inv.tax_total > ZERO and tax_acc:
                lines.append(JournalLineInput(account_id=tax_acc, credit_txn=inv.tax_total, line_memo=f"Tax {inv.invoice_number}"))
            elif inv.tax_total > ZERO:
                lines[1].credit_txn = inv.grand_total

            je = FinancePostingService.create_journal(
                db=db,
                tenant_id=tenant_id,
                company_id=company_id,
                posting_date=inv.invoice_date,
                lines=lines,
                actor_user_id=actor_user_id,
                narration=f"Sales Invoice {inv.invoice_number}",
                source_module="SALES",
                source_doc_type="SALES_INVOICE",
                source_doc_id=inv.id,
                auto_post=True,
                request=request,
            )
            inv.journal_entry_id = je.id

        inv.status = "POSTED"
        if inv.sales_order_id:
            so = db.scalar(select(SalesOrder).where(SalesOrder.id == inv.sales_order_id))
            if so:
                so.status = "INVOICED"
        return inv

    @classmethod
    def record_payment(
        cls,
        db: Session,
        tenant_id: int,
        company_id: int,
        invoice_id: int,
        payment_date: date,
        amount: Decimal,
        payment_method: str,
        actor_user_id: int,
        request=None,
    ) -> CustomerPayment:
        inv = db.scalar(select(SalesInvoice).where(SalesInvoice.id == invoice_id, SalesInvoice.company_id == company_id))
        if not inv or inv.status not in ("POSTED", "PARTIAL_PAID"):
            raise AppError("INVOICE_NOT_PAYABLE", "Only POSTED or PARTIAL_PAID invoices can receive payments.", status_code=409)

        pay_amt = q4(Decimal(amount))
        remaining = q4(inv.grand_total - inv.paid_amount)
        if pay_amt <= ZERO or pay_amt > remaining:
            raise AppError("PAYMENT_INVALID_AMOUNT", f"Payment amount must be <= remaining balance ({remaining:.4f}).", status_code=422)

        je_id = None
        bank_acc = cls._find_acc(db, company_id, "1010")
        ar_acc = cls._find_acc(db, company_id, "1100")
        if bank_acc and ar_acc:
            je = FinancePostingService.create_journal(
                db=db,
                tenant_id=tenant_id,
                company_id=company_id,
                posting_date=payment_date,
                lines=[
                    JournalLineInput(account_id=bank_acc, debit_txn=pay_amt, line_memo=f"Receipt for {inv.invoice_number}"),
                    JournalLineInput(account_id=ar_acc, credit_txn=pay_amt, party_type="CUSTOMER", party_id=inv.customer_id, line_memo=f"Settle AR {inv.invoice_number}"),
                ],
                actor_user_id=actor_user_id,
                narration=f"Customer Payment for {inv.invoice_number}",
                source_module="SALES",
                source_doc_type="CUSTOMER_PAYMENT",
                source_doc_id=inv.id,
                auto_post=True,
                request=request,
            )
            je_id = je.id

        cnt = db.scalar(select(func.count(CustomerPayment.id)).where(CustomerPayment.company_id == company_id)) or 0
        pay = CustomerPayment(
            tenant_id=tenant_id,
            company_id=company_id,
            payment_number=f"RCPT-{payment_date.year}-{cnt + 1:06d}",
            customer_id=inv.customer_id,
            sales_invoice_id=inv.id,
            payment_date=payment_date,
            amount=pay_amt,
            payment_method=payment_method,
            journal_entry_id=je_id,
        )
        db.add(pay)
        inv.paid_amount = q4(inv.paid_amount + pay_amt)
        inv.status = "PAID" if inv.paid_amount >= inv.grand_total else "PARTIAL_PAID"
        db.flush()
        return pay
