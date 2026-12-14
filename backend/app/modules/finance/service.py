"""Central Double-Entry Accounting & Financial Reporting Service (M03)."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.audit import log_tenant_audit
from app.core.database import utcnow
from app.core.responses import AppError
from app.modules.finance.models import Account, FixedAsset, JournalEntry, JournalEntryLine
from app.modules.organisation.models import FinancialPeriod

ZERO = Decimal("0.0000")
Q4 = Decimal("0.0001")


def quantize_money(val: Decimal) -> Decimal:
    return val.quantize(Q4, rounding=ROUND_HALF_UP)


@dataclass
class JournalLineInput:
    account_id: int
    debit_txn: Decimal = ZERO
    credit_txn: Decimal = ZERO
    cost_centre_id: Optional[int] = None
    party_type: Optional[str] = None
    party_id: Optional[int] = None
    line_memo: Optional[str] = None


def validate_double_entry_lines(
    lines: List[JournalLineInput],
    exchange_rate: Decimal = Decimal("1.00000000"),
) -> Tuple[Decimal, Decimal, List[Tuple[JournalLineInput, Decimal, Decimal]]]:
    """Pure double-entry invariant validator. Guarantees exact DECIMAL(18,4) equilibrium."""
    if len(lines) < 2:
        raise AppError("FINANCE_MIN_TWO_LINES", "A journal entry requires at least two lines.", status_code=422)
    if exchange_rate <= Decimal("0"):
        raise AppError("FINANCE_INVALID_FX", "Exchange rate must be strictly positive.", status_code=422)

    total_dr = ZERO
    total_cr = ZERO
    computed: List[Tuple[JournalLineInput, Decimal, Decimal]] = []

    for idx, line in enumerate(lines, start=1):
        dr_t = quantize_money(Decimal(line.debit_txn))
        cr_t = quantize_money(Decimal(line.credit_txn))
        if dr_t < ZERO or cr_t < ZERO:
            raise AppError("FINANCE_NEGATIVE_AMOUNT", f"Line {idx}: debit and credit cannot be negative.", status_code=422)
        if dr_t > ZERO and cr_t > ZERO:
            raise AppError("FINANCE_BOTH_DR_CR", f"Line {idx}: a line cannot have both debit and credit > 0.", status_code=422)
        if dr_t == ZERO and cr_t == ZERO:
            raise AppError("FINANCE_ZERO_LINE", f"Line {idx}: debit or credit must be greater than zero.", status_code=422)

        dr_b = quantize_money(dr_t * exchange_rate)
        cr_b = quantize_money(cr_t * exchange_rate)
        total_dr += dr_b
        total_cr += cr_b
        computed.append((line, dr_b, cr_b))

    if total_dr != total_cr or total_dr <= ZERO:
        raise AppError(
            "FINANCE_UNBALANCED_JOURNAL",
            f"Journal entry is unbalanced: Total Debit ({total_dr:.4f}) != Total Credit ({total_cr:.4f}).",
            status_code=422,
        )
    return total_dr, total_cr, computed


def calculate_monthly_depreciation(
    acquisition_cost: Decimal,
    salvage_value: Decimal,
    useful_life_months: int,
    accumulated_dep: Decimal,
    method: str = "STRAIGHT_LINE",
) -> Decimal:
    """Calculates one month of depreciation without exceeding depreciable base."""
    depreciable_base = quantize_money(acquisition_cost - salvage_value)
    remaining = quantize_money(depreciable_base - accumulated_dep)
    if remaining <= ZERO or useful_life_months <= 0:
        return ZERO

    if method == "STRAIGHT_LINE":
        monthly = quantize_money(depreciable_base / Decimal(useful_life_months))
    elif method == "DECLINING_BALANCE":
        book_value = quantize_money(acquisition_cost - accumulated_dep)
        monthly_rate = (Decimal("2") / Decimal(useful_life_months))
        monthly = quantize_money(book_value * monthly_rate)
    else:
        raise AppError("FINANCE_INVALID_DEP_METHOD", f"Unsupported depreciation method: {method}", status_code=422)

    return min(monthly, remaining)


class FinancePostingService:
    """Authoritative service for all GL postings across Finance, Sales, Procurement, Inventory, HR & Mfg."""

    @staticmethod
    def resolve_open_period(db: Session, company_id: int, posting_date: date) -> FinancialPeriod:
        period = db.scalar(
            select(FinancialPeriod).where(
                FinancialPeriod.company_id == company_id,
                FinancialPeriod.start_date <= posting_date,
                FinancialPeriod.end_date >= posting_date,
            )
        )
        if not period:
            raise AppError(
                "FINANCE_PERIOD_NOT_FOUND",
                f"No financial period configured covering posting date {posting_date.isoformat()}.",
                status_code=422,
            )
        if period.status != "OPEN":
            raise AppError(
                "FINANCE_PERIOD_CLOSED",
                f"Posting date {posting_date.isoformat()} falls in {period.status} period '{period.period_name}'.",
                status_code=422,
            )
        return period

    @staticmethod
    def next_entry_number(db: Session, company_id: int, posting_date: date, prefix: str = "JV") -> str:
        count = db.scalar(
            select(func.count(JournalEntry.id)).where(JournalEntry.company_id == company_id)
        ) or 0
        return f"{prefix}-{posting_date.year}-{count + 1:06d}"

    @classmethod
    def create_journal(
        cls,
        db: Session,
        tenant_id: int,
        company_id: int,
        posting_date: date,
        lines: List[JournalLineInput],
        actor_user_id: int,
        narration: Optional[str] = None,
        source_module: str = "FINANCE",
        source_doc_type: Optional[str] = None,
        source_doc_id: Optional[int] = None,
        currency_code: str = "USD",
        exchange_rate: Decimal = Decimal("1.00000000"),
        idempotency_key: Optional[str] = None,
        auto_post: bool = False,
        request=None,
    ) -> JournalEntry:
        if idempotency_key:
            existing = db.scalar(
                select(JournalEntry).where(
                    JournalEntry.company_id == company_id,
                    JournalEntry.idempotency_key == idempotency_key,
                )
            )
            if existing:
                return existing

        period = cls.resolve_open_period(db, company_id, posting_date)
        total_dr, total_cr, computed_lines = validate_double_entry_lines(lines, exchange_rate)

        # Verify all accounts exist, belong to company, are active, and are posting (non-group) accounts
        account_ids = {l.account_id for l in lines}
        accounts = {
            a.id: a
            for a in db.scalars(
                select(Account).where(Account.company_id == company_id, Account.id.in_(account_ids))
            )
        }
        if len(accounts) != len(account_ids):
            raise AppError("FINANCE_ACCOUNT_NOT_FOUND", "One or more accounts do not exist in this company.", status_code=422)
        for acc in accounts.values():
            if not acc.is_active:
                raise AppError("FINANCE_ACCOUNT_INACTIVE", f"Account {acc.code} ({acc.name}) is inactive.", status_code=422)
            if acc.is_group:
                raise AppError("FINANCE_GROUP_ACCOUNT_POSTING", f"Cannot post directly to group account {acc.code}.", status_code=422)

        entry_number = cls.next_entry_number(db, company_id, posting_date)
        je = JournalEntry(
            tenant_id=tenant_id,
            company_id=company_id,
            financial_period_id=period.id,
            entry_number=entry_number,
            posting_date=posting_date,
            source_module=source_module,
            source_doc_type=source_doc_type,
            source_doc_id=source_doc_id,
            currency_code=currency_code.upper(),
            exchange_rate=exchange_rate,
            total_debit=total_dr,
            total_credit=total_cr,
            status="POSTED" if auto_post else "DRAFT",
            idempotency_key=idempotency_key,
            narration=narration,
            posted_by=actor_user_id if auto_post else None,
            posted_at=utcnow() if auto_post else None,
        )
        db.add(je)
        db.flush()

        for line_in, dr_b, cr_b in computed_lines:
            db.add(
                JournalEntryLine(
                    tenant_id=tenant_id,
                    company_id=company_id,
                    journal_entry_id=je.id,
                    account_id=line_in.account_id,
                    cost_centre_id=line_in.cost_centre_id,
                    party_type=line_in.party_type,
                    party_id=line_in.party_id,
                    debit_base=dr_b,
                    credit_base=cr_b,
                    debit_txn=quantize_money(Decimal(line_in.debit_txn)),
                    credit_txn=quantize_money(Decimal(line_in.credit_txn)),
                    line_memo=line_in.line_memo,
                )
            )

        log_tenant_audit(
            db,
            tenant_id=tenant_id,
            company_id=company_id,
            module_name="finance",
            entity_type="journal_entry",
            entity_id=je.id,
            action="POST" if auto_post else "CREATE_DRAFT",
            actor_user_id=actor_user_id,
            after_json={"entry_number": je.entry_number, "total_debit": f"{je.total_debit:.4f}", "status": je.status},
            request=request,
        )
        return je

    @classmethod
    def post_draft_journal(cls, db: Session, tenant_id: int, company_id: int, journal_id: int, actor_user_id: int, request=None) -> JournalEntry:
        je = db.scalar(select(JournalEntry).where(JournalEntry.id == journal_id, JournalEntry.company_id == company_id))
        if not je:
            raise AppError("JOURNAL_NOT_FOUND", "Journal entry not found.", status_code=404)
        if je.status != "DRAFT":
            raise AppError("JOURNAL_IMMUTABLE", f"Cannot post journal in '{je.status}' status.", status_code=409)

        cls.resolve_open_period(db, company_id, je.posting_date)
        lines = list(db.scalars(select(JournalEntryLine).where(JournalEntryLine.journal_entry_id == je.id)))
        total_dr = sum((l.debit_base for l in lines), ZERO)
        total_cr = sum((l.credit_base for l in lines), ZERO)
        if total_dr != total_cr or total_dr <= ZERO:
            raise AppError("FINANCE_UNBALANCED_JOURNAL", "Draft journal is unbalanced and cannot be posted.", status_code=422)

        je.total_debit = total_dr
        je.total_credit = total_cr
        je.status = "POSTED"
        je.posted_by = actor_user_id
        je.posted_at = utcnow()
        log_tenant_audit(
            db,
            tenant_id=tenant_id,
            company_id=company_id,
            module_name="finance",
            entity_type="journal_entry",
            entity_id=je.id,
            action="POST",
            actor_user_id=actor_user_id,
            after_json={"entry_number": je.entry_number, "total_debit": f"{je.total_debit:.4f}"},
            request=request,
        )
        return je

    @classmethod
    def reverse_posted_journal(
        cls,
        db: Session,
        tenant_id: int,
        company_id: int,
        journal_id: int,
        reversal_date: date,
        actor_user_id: int,
        reason: str = "Reversal",
        request=None,
    ) -> JournalEntry:
        orig = db.scalar(select(JournalEntry).where(JournalEntry.id == journal_id, JournalEntry.company_id == company_id))
        if not orig:
            raise AppError("JOURNAL_NOT_FOUND", "Journal entry not found.", status_code=404)
        if orig.status != "POSTED":
            raise AppError("JOURNAL_NOT_REVERSIBLE", f"Only POSTED journals can be reversed (current: {orig.status}).", status_code=409)

        orig_lines = list(db.scalars(select(JournalEntryLine).where(JournalEntryLine.journal_entry_id == orig.id)))
        mirror_lines = [
            JournalLineInput(
                account_id=l.account_id,
                debit_txn=l.credit_txn,
                credit_txn=l.debit_txn,
                cost_centre_id=l.cost_centre_id,
                party_type=l.party_type,
                party_id=l.party_id,
                line_memo=f"Reversal of {orig.entry_number}: {l.line_memo or ''}".strip(),
            )
            for l in orig_lines
        ]

        rev = cls.create_journal(
            db=db,
            tenant_id=tenant_id,
            company_id=company_id,
            posting_date=reversal_date,
            lines=mirror_lines,
            actor_user_id=actor_user_id,
            narration=f"Reversal of {orig.entry_number} — {reason}",
            source_module=orig.source_module,
            source_doc_type="JOURNAL_REVERSAL",
            source_doc_id=orig.id,
            currency_code=orig.currency_code,
            exchange_rate=orig.exchange_rate,
            auto_post=True,
            request=request,
        )
        rev.reversed_entry_id = orig.id
        orig.status = "REVERSED"
        log_tenant_audit(
            db,
            tenant_id=tenant_id,
            company_id=company_id,
            module_name="finance",
            entity_type="journal_entry",
            entity_id=orig.id,
            action="REVERSE",
            actor_user_id=actor_user_id,
            after_json={"reversed_by_entry": rev.entry_number},
            request=request,
        )
        return rev

    @staticmethod
    def trial_balance(db: Session, company_id: int, as_of_date: Optional[date] = None) -> Dict:
        stmt = (
            select(
                Account.id,
                Account.code,
                Account.name,
                Account.account_type,
                func.coalesce(func.sum(JournalEntryLine.debit_base), 0).label("sum_debit"),
                func.coalesce(func.sum(JournalEntryLine.credit_base), 0).label("sum_credit"),
            )
            .join(JournalEntryLine, JournalEntryLine.account_id == Account.id)
            .join(JournalEntry, JournalEntry.id == JournalEntryLine.journal_entry_id)
            .where(
                Account.company_id == company_id,
                JournalEntry.company_id == company_id,
                JournalEntry.status.in_(["POSTED", "REVERSED"]),
            )
            .group_by(Account.id, Account.code, Account.name, Account.account_type)
            .order_by(Account.code.asc())
        )
        if as_of_date:
            stmt = stmt.where(JournalEntry.posting_date <= as_of_date)

        rows = db.execute(stmt).all()
        items = []
        grand_debit = ZERO
        grand_credit = ZERO
        for r in rows:
            dr = quantize_money(Decimal(r.sum_debit))
            cr = quantize_money(Decimal(r.sum_credit))
            grand_debit += dr
            grand_credit += cr
            net = dr - cr
            items.append(
                {
                    "account_id": r.id,
                    "code": r.code,
                    "name": r.name,
                    "account_type": r.account_type,
                    "debit": f"{dr:.4f}",
                    "credit": f"{cr:.4f}",
                    "net_balance": f"{net:.4f}",
                }
            )
        diff = quantize_money(grand_debit - grand_credit)
        return {
            "as_of_date": as_of_date.isoformat() if as_of_date else None,
            "rows": items,
            "total_debit": f"{grand_debit:.4f}",
            "total_credit": f"{grand_credit:.4f}",
            "difference": f"{diff:.4f}",
            "is_balanced": diff == ZERO,
        }
