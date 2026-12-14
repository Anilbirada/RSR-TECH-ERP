from datetime import date
from decimal import Decimal
from typing import List, Optional
from fastapi import APIRouter, Depends, Header, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.audit import log_tenant_audit
from app.core.database import get_tenant_db
from app.core.deps import AuthenticatedTenantUser, require_permission
from app.core.responses import AppError, paginated_response, success_response
from app.modules.finance.models import (
    Account,
    BankAccount,
    Budget,
    CostCentre,
    FixedAsset,
    JournalEntry,
    JournalEntryLine,
)
from app.modules.finance.service import (
    FinancePostingService,
    JournalLineInput,
    ZERO,
    calculate_monthly_depreciation,
    quantize_money,
)

router = APIRouter(prefix="/finance", tags=["M03 - Finance & Accounting"])

STANDARD_COA = [
    ("1000", "Cash on Hand", "ASSET", False),
    ("1010", "Main Operating Bank Account", "ASSET", False),
    ("1100", "Accounts Receivable Control", "ASSET", True),
    ("1200", "Inventory Asset", "ASSET", True),
    ("1500", "Property, Plant & Equipment", "ASSET", False),
    ("1590", "Accumulated Depreciation", "ASSET", False),
    ("2000", "Accounts Payable Control", "LIABILITY", True),
    ("2100", "GRNI Accrual (Goods Received Not Invoiced)", "LIABILITY", True),
    ("2200", "Tax Payable (GST/VAT/Sales Tax)", "LIABILITY", False),
    ("2300", "Salaries & Payroll Payable", "LIABILITY", False),
    ("3000", "Share Capital / Owner Equity", "EQUITY", False),
    ("3100", "Retained Earnings", "EQUITY", False),
    ("4000", "Product Sales Revenue", "REVENUE", False),
    ("4100", "Service & Project Revenue", "REVENUE", False),
    ("5000", "Cost of Goods Sold (COGS)", "EXPENSE", False),
    ("5100", "Salaries & Wages Expense", "EXPENSE", False),
    ("5200", "Rent & Utilities Expense", "EXPENSE", False),
    ("5300", "Depreciation Expense", "EXPENSE", False),
    ("5400", "General & Administrative Expense", "EXPENSE", False),
]


class AccountCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=40)
    name: str = Field(..., min_length=2, max_length=180)
    account_type: str = Field(..., pattern="^(ASSET|LIABILITY|EQUITY|REVENUE|EXPENSE)$")
    parent_id: Optional[int] = None
    is_group: bool = False
    is_control_account: bool = False
    currency_code: str = Field(default="USD", min_length=3, max_length=3)


class CostCentreCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=160)


class JournalLineReq(BaseModel):
    account_id: int
    debit_txn: Decimal = ZERO
    credit_txn: Decimal = ZERO
    cost_centre_id: Optional[int] = None
    party_type: Optional[str] = None
    party_id: Optional[int] = None
    line_memo: Optional[str] = None


class JournalCreateReq(BaseModel):
    posting_date: date
    narration: Optional[str] = None
    currency_code: str = "USD"
    exchange_rate: Decimal = Decimal("1.00000000")
    auto_post: bool = False
    lines: List[JournalLineReq]


class JournalReverseReq(BaseModel):
    reversal_date: date
    reason: str = Field(default="Accounting adjustment reversal", min_length=3, max_length=300)


class BankAccountCreate(BaseModel):
    gl_account_id: int
    bank_name: str = Field(..., min_length=2, max_length=160)
    account_number_mask: str = Field(..., min_length=4, max_length=40)
    ifsc_swift_code: Optional[str] = None
    currency_code: str = "USD"


class FixedAssetCreate(BaseModel):
    asset_code: str = Field(..., min_length=2, max_length=60)
    name: str = Field(..., min_length=2, max_length=200)
    category_name: str = Field(..., min_length=2, max_length=100)
    acquisition_date: date
    acquisition_cost: Decimal = Field(..., gt=0)
    salvage_value: Decimal = Field(default=ZERO, ge=0)
    useful_life_months: int = Field(..., ge=1, le=600)
    depreciation_method: str = Field(default="STRAIGHT_LINE", pattern="^(STRAIGHT_LINE|DECLINING_BALANCE)$")
    dep_expense_account_id: Optional[int] = None
    accum_dep_account_id: Optional[int] = None


class DepreciateAssetReq(BaseModel):
    posting_date: date


class BudgetCreate(BaseModel):
    fiscal_year_id: int
    account_id: int
    cost_centre_id: Optional[int] = None
    budget_amount: Decimal = Field(..., gt=0)
    status: str = Field(default="APPROVED", pattern="^(DRAFT|APPROVED)$")


# --- Chart of Accounts ---
@router.get("/accounts")
def list_accounts(
    request: Request,
    account_type: Optional[str] = None,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:account:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    stmt = select(Account).where(Account.company_id == auth.company_id)
    if account_type:
        stmt = stmt.where(Account.account_type == account_type.upper())
    rows = list(db.scalars(stmt.order_by(Account.code.asc())))
    return success_response(
        [
            {
                "id": a.id,
                "code": a.code,
                "name": a.name,
                "account_type": a.account_type,
                "parent_id": a.parent_id,
                "is_group": a.is_group,
                "is_control_account": a.is_control_account,
                "currency_code": a.currency_code,
                "is_active": a.is_active,
            }
            for a in rows
        ],
        request,
    )


@router.post("/accounts")
def create_account(
    body: AccountCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:account:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    dup = db.scalar(select(Account).where(Account.company_id == auth.company_id, Account.code == body.code.upper()))
    if dup:
        raise AppError("FINANCE_DUPLICATE_ACCOUNT", "Account code already exists in this company.", status_code=409)
    acc = Account(
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        code=body.code.upper(),
        name=body.name,
        account_type=body.account_type,
        parent_id=body.parent_id,
        is_group=body.is_group,
        is_control_account=body.is_control_account,
        currency_code=body.currency_code.upper(),
    )
    db.add(acc)
    db.flush()
    log_tenant_audit(
        db,
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        module_name="finance",
        entity_type="account",
        entity_id=acc.id,
        action="CREATE",
        actor_user_id=auth.user.id,
        after_json={"code": acc.code, "name": acc.name, "type": acc.account_type},
        request=request,
    )
    db.commit()
    return success_response({"id": acc.id, "code": acc.code, "name": acc.name}, request, status_code=201)


@router.post("/accounts/seed-standard-coa")
def seed_standard_coa(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:account:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    created = 0
    for code, name, atype, is_ctrl in STANDARD_COA:
        exists = db.scalar(select(Account).where(Account.company_id == auth.company_id, Account.code == code))
        if not exists:
            db.add(
                Account(
                    tenant_id=auth.tenant.id,
                    company_id=auth.company_id,
                    code=code,
                    name=name,
                    account_type=atype,
                    is_control_account=is_ctrl,
                )
            )
            created += 1
    db.commit()
    return success_response({"created_accounts": created}, request, status_code=201)


# --- Cost Centres ---
@router.get("/cost-centres")
def list_cost_centres(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:account:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(CostCentre).where(CostCentre.company_id == auth.company_id).order_by(CostCentre.code.asc())))
    return success_response([{"id": c.id, "code": c.code, "name": c.name, "is_active": c.is_active} for c in rows], request)


@router.post("/cost-centres")
def create_cost_centre(
    body: CostCentreCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:account:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    cc = CostCentre(tenant_id=auth.tenant.id, company_id=auth.company_id, code=body.code.upper(), name=body.name)
    db.add(cc)
    db.commit()
    return success_response({"id": cc.id, "code": cc.code, "name": cc.name}, request, status_code=201)


# --- Journal Entries (Double-Entry & Immutable) ---
@router.get("/journal-entries")
def list_journal_entries(
    request: Request,
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:journal:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    stmt = select(JournalEntry).where(JournalEntry.company_id == auth.company_id)
    if status:
        stmt = stmt.where(JournalEntry.status == status.upper())
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = list(db.scalars(stmt.order_by(JournalEntry.id.desc()).offset((page - 1) * page_size).limit(page_size)))
    return paginated_response(
        [
            {
                "id": j.id,
                "entry_number": j.entry_number,
                "posting_date": j.posting_date.isoformat(),
                "source_module": j.source_module,
                "currency_code": j.currency_code,
                "total_debit": f"{j.total_debit:.4f}",
                "total_credit": f"{j.total_credit:.4f}",
                "status": j.status,
                "narration": j.narration,
                "reversed_entry_id": j.reversed_entry_id,
                "posted_at": j.posted_at.isoformat() if j.posted_at else None,
            }
            for j in rows
        ],
        page,
        page_size,
        total,
        request,
    )


@router.post("/journal-entries")
def create_journal_entry(
    body: JournalCreateReq,
    request: Request,
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:journal:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    if body.auto_post and "*" not in auth.permissions and "finance:journal:post" not in auth.permissions:
        raise AppError("PERMISSION_DENIED", "Missing required permission: finance:journal:post", status_code=403)
    je = FinancePostingService.create_journal(
        db=db,
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        posting_date=body.posting_date,
        lines=[JournalLineInput(**l.model_dump()) for l in body.lines],
        actor_user_id=auth.user.id,
        narration=body.narration,
        currency_code=body.currency_code,
        exchange_rate=body.exchange_rate,
        idempotency_key=idempotency_key,
        auto_post=body.auto_post,
        request=request,
    )
    db.commit()
    return success_response(
        {
            "id": je.id,
            "entry_number": je.entry_number,
            "status": je.status,
            "total_debit": f"{je.total_debit:.4f}",
            "total_credit": f"{je.total_credit:.4f}",
        },
        request,
        status_code=201,
    )


@router.post("/journal-entries/{journal_id}/post")
def post_journal_entry(
    journal_id: int,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:journal:post", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    je = FinancePostingService.post_draft_journal(
        db=db,
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        journal_id=journal_id,
        actor_user_id=auth.user.id,
        request=request,
    )
    db.commit()
    return success_response({"id": je.id, "entry_number": je.entry_number, "status": je.status}, request)


@router.post("/journal-entries/{journal_id}/reverse")
def reverse_journal_entry(
    journal_id: int,
    body: JournalReverseReq,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:journal:post", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rev = FinancePostingService.reverse_posted_journal(
        db=db,
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        journal_id=journal_id,
        reversal_date=body.reversal_date,
        actor_user_id=auth.user.id,
        reason=body.reason,
        request=request,
    )
    db.commit()
    return success_response(
        {"reversal_id": rev.id, "reversal_entry_number": rev.entry_number, "original_id": journal_id},
        request,
        status_code=201,
    )


@router.delete("/journal-entries/{journal_id}")
def delete_draft_journal(
    journal_id: int,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:journal:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    je = db.scalar(select(JournalEntry).where(JournalEntry.id == journal_id, JournalEntry.company_id == auth.company_id))
    if not je:
        raise AppError("JOURNAL_NOT_FOUND", "Journal entry not found.", status_code=404)
    if je.status != "DRAFT":
        raise AppError(
            "JOURNAL_IMMUTABLE",
            "Posted or reversed financial journals cannot be deleted. Use controlled reversal instead.",
            status_code=409,
        )
    db.query(JournalEntryLine).filter(JournalEntryLine.journal_entry_id == je.id).delete()
    db.delete(je)
    db.commit()
    return success_response({"deleted": True, "id": journal_id}, request)


# --- Banking ---
@router.get("/bank-accounts")
def list_bank_accounts(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:account:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(BankAccount).where(BankAccount.company_id == auth.company_id)))
    return success_response(
        [
            {
                "id": b.id,
                "bank_name": b.bank_name,
                "account_number_mask": b.account_number_mask,
                "ifsc_swift_code": b.ifsc_swift_code,
                "gl_account_id": b.gl_account_id,
                "currency_code": b.currency_code,
            }
            for b in rows
        ],
        request,
    )


@router.post("/bank-accounts")
def create_bank_account(
    body: BankAccountCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:account:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    ba = BankAccount(tenant_id=auth.tenant.id, company_id=auth.company_id, **body.model_dump())
    db.add(ba)
    db.commit()
    return success_response({"id": ba.id, "bank_name": ba.bank_name}, request, status_code=201)


# --- Fixed Assets & Depreciation ---
@router.get("/fixed-assets")
def list_fixed_assets(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:account:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(FixedAsset).where(FixedAsset.company_id == auth.company_id).order_by(FixedAsset.id.desc())))
    return success_response(
        [
            {
                "id": fa.id,
                "asset_code": fa.asset_code,
                "name": fa.name,
                "category_name": fa.category_name,
                "acquisition_date": fa.acquisition_date.isoformat(),
                "acquisition_cost": f"{fa.acquisition_cost:.4f}",
                "accumulated_dep": f"{fa.accumulated_dep:.4f}",
                "net_book_value": f"{quantize_money(fa.acquisition_cost - fa.accumulated_dep):.4f}",
                "depreciation_method": fa.depreciation_method,
                "status": fa.status,
            }
            for fa in rows
        ],
        request,
    )


@router.post("/fixed-assets")
def create_fixed_asset(
    body: FixedAssetCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:account:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    fa = FixedAsset(tenant_id=auth.tenant.id, company_id=auth.company_id, **body.model_dump())
    db.add(fa)
    db.commit()
    return success_response({"id": fa.id, "asset_code": fa.asset_code}, request, status_code=201)


@router.post("/fixed-assets/{asset_id}/depreciate")
def depreciate_fixed_asset(
    asset_id: int,
    body: DepreciateAssetReq,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:journal:post", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    fa = db.scalar(select(FixedAsset).where(FixedAsset.id == asset_id, FixedAsset.company_id == auth.company_id))
    if not fa or fa.status != "ACTIVE":
        raise AppError("ASSET_NOT_FOUND", "Active fixed asset not found.", status_code=404)
    if not fa.dep_expense_account_id or not fa.accum_dep_account_id:
        raise AppError("ASSET_ACCOUNTS_MISSING", "Configure depreciation expense and accumulated depreciation GL accounts on this asset.", status_code=422)

    dep_amt = calculate_monthly_depreciation(
        fa.acquisition_cost, fa.salvage_value, fa.useful_life_months, fa.accumulated_dep, fa.depreciation_method
    )
    if dep_amt <= ZERO:
        raise AppError("ASSET_FULLY_DEPRECIATED", "Asset is already fully depreciated.", status_code=409)

    je = FinancePostingService.create_journal(
        db=db,
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        posting_date=body.posting_date,
        lines=[
            JournalLineInput(account_id=fa.dep_expense_account_id, debit_txn=dep_amt, line_memo=f"Depreciation: {fa.asset_code}"),
            JournalLineInput(account_id=fa.accum_dep_account_id, credit_txn=dep_amt, line_memo=f"Accum Dep: {fa.asset_code}"),
        ],
        actor_user_id=auth.user.id,
        narration=f"Monthly depreciation for {fa.asset_code} ({fa.name})",
        source_module="FIXED_ASSETS",
        source_doc_type="DEPRECIATION",
        source_doc_id=fa.id,
        auto_post=True,
        request=request,
    )
    fa.accumulated_dep = quantize_money(fa.accumulated_dep + dep_amt)
    db.commit()
    return success_response(
        {"asset_id": fa.id, "depreciation_amount": f"{dep_amt:.4f}", "journal_entry_number": je.entry_number},
        request,
    )


# --- Budgets ---
@router.get("/budgets")
def list_budgets(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:report:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(Budget).where(Budget.company_id == auth.company_id)))
    return success_response(
        [
            {
                "id": b.id,
                "fiscal_year_id": b.fiscal_year_id,
                "account_id": b.account_id,
                "cost_centre_id": b.cost_centre_id,
                "budget_amount": f"{b.budget_amount:.4f}",
                "status": b.status,
            }
            for b in rows
        ],
        request,
    )


@router.post("/budgets")
def create_budget(
    body: BudgetCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:account:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    b = Budget(tenant_id=auth.tenant.id, company_id=auth.company_id, **body.model_dump())
    db.add(b)
    db.commit()
    return success_response({"id": b.id, "budget_amount": f"{b.budget_amount:.4f}"}, request, status_code=201)


# --- Financial Statements & Real-DB Finance Dashboard ---
@router.get("/reports/trial-balance")
def get_trial_balance(
    request: Request,
    as_of_date: Optional[date] = None,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:report:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    return success_response(FinancePostingService.trial_balance(db, auth.company_id, as_of_date), request)


@router.get("/reports/profit-and-loss")
def get_profit_and_loss(
    request: Request,
    as_of_date: Optional[date] = None,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:report:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    tb = FinancePostingService.trial_balance(db, auth.company_id, as_of_date)
    revenues = []
    expenses = []
    total_rev = ZERO
    total_exp = ZERO
    for r in tb["rows"]:
        dr = Decimal(r["debit"])
        cr = Decimal(r["credit"])
        if r["account_type"] == "REVENUE":
            amt = quantize_money(cr - dr)
            total_rev += amt
            revenues.append({"code": r["code"], "name": r["name"], "amount": f"{amt:.4f}"})
        elif r["account_type"] == "EXPENSE":
            amt = quantize_money(dr - cr)
            total_exp += amt
            expenses.append({"code": r["code"], "name": r["name"], "amount": f"{amt:.4f}"})
    net_profit = quantize_money(total_rev - total_exp)
    return success_response(
        {
            "revenues": revenues,
            "expenses": expenses,
            "total_revenue": f"{total_rev:.4f}",
            "total_expenses": f"{total_exp:.4f}",
            "net_profit": f"{net_profit:.4f}",
        },
        request,
    )


@router.get("/reports/balance-sheet")
def get_balance_sheet(
    request: Request,
    as_of_date: Optional[date] = None,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:report:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    tb = FinancePostingService.trial_balance(db, auth.company_id, as_of_date)
    assets, liabilities, equity = [], [], []
    tot_a = tot_l = tot_e = tot_rev = tot_exp = ZERO

    for r in tb["rows"]:
        dr = Decimal(r["debit"])
        cr = Decimal(r["credit"])
        t = r["account_type"]
        if t == "ASSET":
            amt = quantize_money(dr - cr)
            tot_a += amt
            assets.append({"code": r["code"], "name": r["name"], "amount": f"{amt:.4f}"})
        elif t == "LIABILITY":
            amt = quantize_money(cr - dr)
            tot_l += amt
            liabilities.append({"code": r["code"], "name": r["name"], "amount": f"{amt:.4f}"})
        elif t == "EQUITY":
            amt = quantize_money(cr - dr)
            tot_e += amt
            equity.append({"code": r["code"], "name": r["name"], "amount": f"{amt:.4f}"})
        elif t == "REVENUE":
            tot_rev += quantize_money(cr - dr)
        elif t == "EXPENSE":
            tot_exp += quantize_money(dr - cr)

    current_earnings = quantize_money(tot_rev - tot_exp)
    tot_l_and_e = quantize_money(tot_l + tot_e + current_earnings)
    diff = quantize_money(tot_a - tot_l_and_e)
    return success_response(
        {
            "assets": assets,
            "liabilities": liabilities,
            "equity": equity,
            "current_earnings": f"{current_earnings:.4f}",
            "total_assets": f"{tot_a:.4f}",
            "total_liabilities": f"{tot_l:.4f}",
            "total_equity_with_earnings": f"{quantize_money(tot_e + current_earnings):.4f}",
            "balance_difference": f"{diff:.4f}",
            "is_balanced": diff == ZERO,
        },
        request,
    )


@router.get("/dashboard")
def finance_dashboard(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("finance:report:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    tb = FinancePostingService.trial_balance(db, auth.company_id)
    rev = exp = assets = liab = ZERO
    for r in tb["rows"]:
        dr, cr = Decimal(r["debit"]), Decimal(r["credit"])
        if r["account_type"] == "REVENUE":
            rev += cr - dr
        elif r["account_type"] == "EXPENSE":
            exp += dr - cr
        elif r["account_type"] == "ASSET":
            assets += dr - cr
        elif r["account_type"] == "LIABILITY":
            liab += cr - dr

    posted_count = db.scalar(
        select(func.count(JournalEntry.id)).where(
            JournalEntry.company_id == auth.company_id, JournalEntry.status == "POSTED"
        )
    ) or 0
    return success_response(
        {
            "total_revenue": f"{quantize_money(rev):.4f}",
            "total_expenses": f"{quantize_money(exp):.4f}",
            "net_profit": f"{quantize_money(rev - exp):.4f}",
            "total_assets": f"{quantize_money(assets):.4f}",
            "total_liabilities": f"{quantize_money(liab):.4f}",
            "posted_journals": posted_count,
            "trial_balance_ok": tb["is_balanced"],
        },
        request,
    )
