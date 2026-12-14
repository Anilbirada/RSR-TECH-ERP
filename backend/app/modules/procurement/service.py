"""Procurement Service with Three-Way Matching & Inventory/GL Integration (M06)."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.responses import AppError
from app.modules.finance.models import Account
from app.modules.finance.service import FinancePostingService, JournalLineInput
from app.modules.inventory.service import InventoryLedgerService, q4
from app.modules.procurement.models import GoodsReceiptNote, PurchaseOrder, VendorInvoice

ZERO = Decimal("0.0000")


@dataclass
class ThreeWayMatchResult:
    status: str  # MATCHED | MATCH_EXCEPTION
    reasons: List[str]


def evaluate_three_way_match(
    po_qty: Decimal,
    grn_qty: Decimal,
    bill_qty: Decimal,
    po_unit_price: Decimal,
    bill_unit_price: Decimal,
    price_tolerance_pct: Decimal = Decimal("1.00"),
) -> ThreeWayMatchResult:
    """Pure 3-way matching engine: PO -> GRN -> Supplier Invoice."""
    reasons: List[str] = []
    if bill_qty > grn_qty:
        reasons.append(f"Billed qty ({bill_qty:.4f}) exceeds GRN received qty ({grn_qty:.4f}).")
    if grn_qty > po_qty:
        reasons.append(f"GRN received qty ({grn_qty:.4f}) exceeds PO ordered qty ({po_qty:.4f}).")
    if po_unit_price > ZERO:
        variance_pct = (abs(bill_unit_price - po_unit_price) / po_unit_price) * Decimal("100")
        if variance_pct > price_tolerance_pct:
            reasons.append(
                f"Unit price variance ({variance_pct.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}%) "
                f"exceeds tolerance ({price_tolerance_pct}%)."
            )
    elif bill_unit_price != po_unit_price:
        reasons.append("Unit price mismatch against zero-cost PO.")

    return ThreeWayMatchResult(status="MATCH_EXCEPTION" if reasons else "MATCHED", reasons=reasons)


class ProcurementService:
    @staticmethod
    def _find_account_id(db: Session, company_id: int, code: str) -> Optional[int]:
        acc = db.scalar(select(Account).where(Account.company_id == company_id, Account.code == code, Account.is_active == True))  # noqa: E712
        return acc.id if acc else None

    @classmethod
    def post_grn(
        cls,
        db: Session,
        tenant_id: int,
        company_id: int,
        grn_id: int,
        actor_user_id: int,
        request=None,
    ) -> GoodsReceiptNote:
        grn = db.scalar(select(GoodsReceiptNote).where(GoodsReceiptNote.id == grn_id, GoodsReceiptNote.company_id == company_id))
        if not grn:
            raise AppError("GRN_NOT_FOUND", "Goods Receipt Note not found.", status_code=404)
        if grn.status != "DRAFT":
            raise AppError("GRN_ALREADY_POSTED", "GRN has already been posted.", status_code=409)
        if grn.qc_status != "PASSED":
            raise AppError("GRN_QC_REQUIRED", "Incoming Quality Inspection must be PASSED before posting GRN.", status_code=422)

        po = db.scalar(select(PurchaseOrder).where(PurchaseOrder.id == grn.purchase_order_id, PurchaseOrder.company_id == company_id))
        if not po or po.status not in ("APPROVED", "PARTIAL_RECEIVED"):
            raise AppError("PO_INVALID_STATE", "Purchase Order must be APPROVED before receiving goods.", status_code=409)

        receipt_val = q4(grn.qty_received * po.unit_price)
        je_id: Optional[int] = None
        inv_acc = cls._find_account_id(db, company_id, "1200")
        grni_acc = cls._find_account_id(db, company_id, "2100")
        if inv_acc and grni_acc and receipt_val > ZERO:
            je = FinancePostingService.create_journal(
                db=db,
                tenant_id=tenant_id,
                company_id=company_id,
                posting_date=grn.received_date,
                lines=[
                    JournalLineInput(account_id=inv_acc, debit_txn=receipt_val, line_memo=f"GRN {grn.grn_number} Inventory"),
                    JournalLineInput(account_id=grni_acc, credit_txn=receipt_val, line_memo=f"GRN {grn.grn_number} GRNI Accrual"),
                ],
                actor_user_id=actor_user_id,
                narration=f"Goods Receipt {grn.grn_number} for PO {po.po_number}",
                source_module="PROCUREMENT",
                source_doc_type="GRN",
                source_doc_id=grn.id,
                auto_post=True,
                request=request,
            )
            je_id = je.id

        InventoryLedgerService.record_movement(
            db=db,
            tenant_id=tenant_id,
            company_id=company_id,
            warehouse_id=grn.warehouse_id,
            product_id=po.product_id,
            movement_type="RECEIPT",
            qty_change=grn.qty_received,
            unit_cost=po.unit_price,
            source_doc_type="GRN",
            source_doc_id=grn.id,
            journal_entry_id=je_id,
            actor_user_id=actor_user_id,
            request=request,
        )

        po.qty_received = q4(po.qty_received + grn.qty_received)
        po.status = "RECEIVED" if po.qty_received >= po.qty_ordered else "PARTIAL_RECEIVED"
        grn.status = "POSTED"
        grn.journal_entry_id = je_id
        return grn

    @classmethod
    def post_vendor_invoice(
        cls,
        db: Session,
        tenant_id: int,
        company_id: int,
        bill_id: int,
        actor_user_id: int,
        override_match: bool = False,
        request=None,
    ) -> VendorInvoice:
        bill = db.scalar(select(VendorInvoice).where(VendorInvoice.id == bill_id, VendorInvoice.company_id == company_id))
        if not bill:
            raise AppError("BILL_NOT_FOUND", "Vendor invoice not found.", status_code=404)
        if bill.status != "DRAFT":
            raise AppError("BILL_ALREADY_POSTED", "Vendor invoice is already posted.", status_code=409)

        if bill.purchase_order_id and bill.grn_id:
            po = db.scalar(select(PurchaseOrder).where(PurchaseOrder.id == bill.purchase_order_id))
            grn = db.scalar(select(GoodsReceiptNote).where(GoodsReceiptNote.id == bill.grn_id))
            if not po or not grn:
                raise AppError("MATCH_DOCS_MISSING", "Linked PO or GRN not found for 3-way matching.", status_code=422)
            match = evaluate_three_way_match(
                po_qty=po.qty_ordered,
                grn_qty=grn.qty_received,
                bill_qty=bill.billed_qty,
                po_unit_price=po.unit_price,
                bill_unit_price=bill.billed_unit_price,
            )
            if match.status == "MATCH_EXCEPTION" and not override_match:
                bill.three_way_match = "MATCH_EXCEPTION"
                db.commit()
                raise AppError(
                    "PROCUREMENT_THREE_WAY_MATCH_EXCEPTION",
                    "Three-way match exception detected: " + "; ".join(match.reasons),
                    status_code=422,
                )
            bill.three_way_match = "OVERRIDDEN" if match.status == "MATCH_EXCEPTION" else "MATCHED"

        grni_acc = cls._find_account_id(db, company_id, "2100")
        ap_acc = cls._find_account_id(db, company_id, "2000")
        if grni_acc and ap_acc and bill.grand_total > ZERO:
            je = FinancePostingService.create_journal(
                db=db,
                tenant_id=tenant_id,
                company_id=company_id,
                posting_date=bill.bill_date,
                lines=[
                    JournalLineInput(account_id=grni_acc, debit_txn=bill.grand_total, line_memo=f"Clear GRNI for {bill.bill_number}"),
                    JournalLineInput(account_id=ap_acc, credit_txn=bill.grand_total, party_type="SUPPLIER", party_id=bill.supplier_id, line_memo=f"AP {bill.bill_number}"),
                ],
                actor_user_id=actor_user_id,
                narration=f"Vendor Invoice {bill.bill_number}",
                source_module="PROCUREMENT",
                source_doc_type="VENDOR_INVOICE",
                source_doc_id=bill.id,
                auto_post=True,
                request=request,
            )
            bill.journal_entry_id = je.id

        bill.status = "POSTED"
        return bill
