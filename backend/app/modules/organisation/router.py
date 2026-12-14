from datetime import date
from typing import Any, Optional
from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.audit import log_tenant_audit
from app.core.database import get_tenant_db, utcnow
from app.core.deps import AuthenticatedTenantUser, get_current_tenant_user, require_permission
from app.core.responses import AppError, paginated_response, success_response
from app.modules.organisation.models import (
    Branch,
    BusinessUnit,
    Company,
    Department,
    FinancialPeriod,
    FiscalYear,
    Organisation,
)

router = APIRouter(prefix="/org", tags=["M01 - Organisation Management"])


class OrganisationCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=200)


class CompanyCreate(BaseModel):
    organisation_id: int
    code: str = Field(..., min_length=2, max_length=50)
    legal_name: str = Field(..., min_length=2, max_length=220)
    trade_name: Optional[str] = None
    tax_registration_no: Optional[str] = None
    base_currency: str = Field(default="USD", min_length=3, max_length=3)
    timezone: str = "UTC"
    allow_negative_stock: bool = False
    inventory_valuation: str = "WEIGHTED_AVG"


class BranchCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=180)
    is_headquarters: bool = False
    address_json: Optional[Any] = None


class DepartmentCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=160)
    parent_id: Optional[int] = None


class BusinessUnitCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=160)


class FiscalYearCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=60)
    start_date: date
    end_date: date


class FinancialPeriodCreate(BaseModel):
    fiscal_year_id: int
    period_name: str = Field(..., min_length=2, max_length=40)
    start_date: date
    end_date: date


@router.get("/organisations")
def list_organisations(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("org:organisation:read")),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(Organisation).order_by(Organisation.id.asc())))
    return success_response(
        [{"id": o.id, "code": o.code, "name": o.name, "is_active": o.is_active} for o in rows],
        request,
    )


@router.post("/organisations")
def create_organisation(
    body: OrganisationCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("org:organisation:write")),
    db: Session = Depends(get_tenant_db),
):
    existing = db.scalar(select(Organisation).where(Organisation.code == body.code.upper()))
    if existing:
        raise AppError("ORG_DUPLICATE_CODE", "Organisation code already exists.", status_code=409)
    org = Organisation(tenant_id=auth.tenant.id, code=body.code.upper(), name=body.name)
    db.add(org)
    db.flush()
    log_tenant_audit(
        db,
        tenant_id=auth.tenant.id,
        module_name="organisation",
        entity_type="organisation",
        entity_id=org.id,
        action="CREATE",
        actor_user_id=auth.user.id,
        after_json={"code": org.code, "name": org.name},
        request=request,
    )
    db.commit()
    return success_response({"id": org.id, "code": org.code, "name": org.name}, request, status_code=201)


@router.get("/companies")
def list_companies(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    auth: AuthenticatedTenantUser = Depends(get_current_tenant_user),
    db: Session = Depends(get_tenant_db),
):
    stmt = select(Company)
    if not auth.has_tenant_wide_role:
        if not auth.authorised_company_ids:
            return paginated_response([], page, page_size, 0, request)
        stmt = stmt.where(Company.id.in_(auth.authorised_company_ids))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = list(db.scalars(stmt.order_by(Company.id.asc()).offset((page - 1) * page_size).limit(page_size)))
    data = [
        {
            "id": c.id,
            "organisation_id": c.organisation_id,
            "code": c.code,
            "legal_name": c.legal_name,
            "trade_name": c.trade_name,
            "tax_registration_no": c.tax_registration_no,
            "base_currency": c.base_currency,
            "timezone": c.timezone,
            "allow_negative_stock": c.allow_negative_stock,
            "inventory_valuation": c.inventory_valuation,
            "is_active": c.is_active,
        }
        for c in rows
    ]
    return paginated_response(data, page, page_size, total, request)


@router.post("/companies")
def create_company(
    body: CompanyCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("org:company:write")),
    db: Session = Depends(get_tenant_db),
):
    org = db.scalar(select(Organisation).where(Organisation.id == body.organisation_id))
    if not org:
        raise AppError("ORG_NOT_FOUND", "Organisation not found.", status_code=404)
    dup = db.scalar(select(Company).where(Company.code == body.code.upper()))
    if dup:
        raise AppError("COMPANY_DUPLICATE_CODE", "Company code already exists.", status_code=409)
    comp = Company(
        tenant_id=auth.tenant.id,
        organisation_id=body.organisation_id,
        code=body.code.upper(),
        legal_name=body.legal_name,
        trade_name=body.trade_name,
        tax_registration_no=body.tax_registration_no,
        base_currency=body.base_currency.upper(),
        timezone=body.timezone,
        allow_negative_stock=body.allow_negative_stock,
        inventory_valuation=body.inventory_valuation,
    )
    db.add(comp)
    db.flush()
    log_tenant_audit(
        db,
        tenant_id=auth.tenant.id,
        company_id=comp.id,
        module_name="organisation",
        entity_type="company",
        entity_id=comp.id,
        action="CREATE",
        actor_user_id=auth.user.id,
        after_json={"code": comp.code, "legal_name": comp.legal_name},
        request=request,
    )
    db.commit()
    return success_response(
        {"id": comp.id, "code": comp.code, "legal_name": comp.legal_name, "base_currency": comp.base_currency},
        request,
        status_code=201,
    )


@router.get("/branches")
def list_branches(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("org:branch:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(Branch).where(Branch.company_id == auth.company_id).order_by(Branch.id.asc())))
    return success_response(
        [
            {
                "id": b.id,
                "company_id": b.company_id,
                "code": b.code,
                "name": b.name,
                "is_headquarters": b.is_headquarters,
                "is_active": b.is_active,
            }
            for b in rows
        ],
        request,
    )


@router.post("/branches")
def create_branch(
    body: BranchCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("org:branch:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    dup = db.scalar(
        select(Branch).where(Branch.company_id == auth.company_id, Branch.code == body.code.upper())
    )
    if dup:
        raise AppError("BRANCH_DUPLICATE_CODE", "Branch code already exists in this company.", status_code=409)
    branch = Branch(
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        code=body.code.upper(),
        name=body.name,
        is_headquarters=body.is_headquarters,
        address_json=body.address_json,
    )
    db.add(branch)
    db.flush()
    log_tenant_audit(
        db,
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        module_name="organisation",
        entity_type="branch",
        entity_id=branch.id,
        action="CREATE",
        actor_user_id=auth.user.id,
        after_json={"code": branch.code, "name": branch.name},
        request=request,
    )
    db.commit()
    return success_response({"id": branch.id, "code": branch.code, "name": branch.name}, request, status_code=201)


@router.get("/departments")
def list_departments(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("org:department:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(Department).where(Department.company_id == auth.company_id).order_by(Department.id.asc())))
    return success_response(
        [
            {"id": d.id, "company_id": d.company_id, "parent_id": d.parent_id, "code": d.code, "name": d.name, "is_active": d.is_active}
            for d in rows
        ],
        request,
    )


@router.post("/departments")
def create_department(
    body: DepartmentCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("org:department:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    dup = db.scalar(
        select(Department).where(Department.company_id == auth.company_id, Department.code == body.code.upper())
    )
    if dup:
        raise AppError("DEPT_DUPLICATE_CODE", "Department code already exists in this company.", status_code=409)
    dept = Department(
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        parent_id=body.parent_id,
        code=body.code.upper(),
        name=body.name,
    )
    db.add(dept)
    db.flush()
    log_tenant_audit(
        db,
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        module_name="organisation",
        entity_type="department",
        entity_id=dept.id,
        action="CREATE",
        actor_user_id=auth.user.id,
        after_json={"code": dept.code, "name": dept.name},
        request=request,
    )
    db.commit()
    return success_response({"id": dept.id, "code": dept.code, "name": dept.name}, request, status_code=201)


@router.get("/business-units")
def list_business_units(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("org:branch:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(BusinessUnit).where(BusinessUnit.company_id == auth.company_id)))
    return success_response([{"id": bu.id, "code": bu.code, "name": bu.name, "is_active": bu.is_active} for bu in rows], request)


@router.post("/business-units")
def create_business_unit(
    body: BusinessUnitCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("org:branch:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    bu = BusinessUnit(tenant_id=auth.tenant.id, company_id=auth.company_id, code=body.code.upper(), name=body.name)
    db.add(bu)
    db.commit()
    return success_response({"id": bu.id, "code": bu.code, "name": bu.name}, request, status_code=201)


@router.get("/fiscal-years")
def list_fiscal_years(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("org:fiscal:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    fys = list(db.scalars(select(FiscalYear).where(FiscalYear.company_id == auth.company_id).order_by(FiscalYear.start_date.desc())))
    periods = list(db.scalars(select(FinancialPeriod).where(FinancialPeriod.company_id == auth.company_id).order_by(FinancialPeriod.start_date.asc())))
    by_fy: dict[int, list[dict]] = {}
    for p in periods:
        by_fy.setdefault(p.fiscal_year_id, []).append(
            {
                "id": p.id,
                "period_name": p.period_name,
                "start_date": p.start_date.isoformat(),
                "end_date": p.end_date.isoformat(),
                "status": p.status,
            }
        )
    return success_response(
        [
            {
                "id": fy.id,
                "name": fy.name,
                "start_date": fy.start_date.isoformat(),
                "end_date": fy.end_date.isoformat(),
                "status": fy.status,
                "periods": by_fy.get(fy.id, []),
            }
            for fy in fys
        ],
        request,
    )


@router.post("/fiscal-years")
def create_fiscal_year(
    body: FiscalYearCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("org:fiscal:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    if body.end_date <= body.start_date:
        raise AppError("INVALID_DATE_RANGE", "Fiscal year end_date must be after start_date.", status_code=422)
    fy = FiscalYear(
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        name=body.name,
        start_date=body.start_date,
        end_date=body.end_date,
    )
    db.add(fy)
    db.commit()
    return success_response({"id": fy.id, "name": fy.name, "status": fy.status}, request, status_code=201)


@router.post("/financial-periods/{period_id}/close")
def close_financial_period(
    period_id: int,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("org:fiscal:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    period = db.scalar(
        select(FinancialPeriod).where(FinancialPeriod.id == period_id, FinancialPeriod.company_id == auth.company_id)
    )
    if not period:
        raise AppError("PERIOD_NOT_FOUND", "Financial period not found.", status_code=404)
    period.status = "CLOSED"
    period.closed_at = utcnow()
    log_tenant_audit(
        db,
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        module_name="organisation",
        entity_type="financial_period",
        entity_id=period.id,
        action="CLOSE_PERIOD",
        actor_user_id=auth.user.id,
        request=request,
    )
    db.commit()
    return success_response({"id": period.id, "status": period.status}, request)
