import uuid
from datetime import timedelta
from decimal import Decimal
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.audit import log_platform_audit
from app.core.database import get_platform_db, utcnow
from app.core.deps import get_current_platform_user
from app.core.responses import AppError, paginated_response, success_response
from app.core.security import create_access_token, verify_password
from app.modules.platform_console.models import (
    DemoRequest,
    PlatformAuditLog,
    PlatformUser,
    SubscriptionPlan,
    Tenant,
    TenantSubscription,
)

platform_router = APIRouter(prefix="/platform", tags=["M12 - Platform Console (SaaS)"])
public_router = APIRouter(prefix="/public", tags=["Public"])


class PlatformLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)


class TenantCreateRequest(BaseModel):
    slug: str = Field(..., min_length=2, max_length=80)
    name: str = Field(..., min_length=2, max_length=200)
    industry_type: str = "GENERAL"
    isolation_mode: str = "SHARED_DB"
    primary_email: EmailStr
    country_code: str = "US"
    default_currency: str = "USD"


class DemoRequestCreate(BaseModel):
    company_name: str = Field(..., min_length=2, max_length=200)
    contact_name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    phone: Optional[str] = None
    industry: Optional[str] = None
    employee_range: Optional[str] = None
    notes: Optional[str] = None


class PlanCreateRequest(BaseModel):
    code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=120)
    billing_cycle: str = "MONTHLY"
    base_price: Decimal = Decimal("0.0000")
    currency_code: str = "USD"
    max_users: int = 25
    max_companies: int = 3
    max_storage_gb: int = 50
    included_modules: List[str] = Field(default_factory=list)


@public_router.post("/demo-requests")
def submit_demo_request(
    body: DemoRequestCreate,
    request: Request,
    db: Session = Depends(get_platform_db),
):
    dr = DemoRequest(**body.model_dump())
    db.add(dr)
    db.commit()
    return success_response({"id": dr.id, "status": dr.status}, request, status_code=201)


@platform_router.post("/auth/login")
def platform_login(
    body: PlatformLoginRequest,
    request: Request,
    db: Session = Depends(get_platform_db),
):
    puser = db.scalar(select(PlatformUser).where(PlatformUser.email == body.email.lower().strip()))
    if not puser or not puser.is_active or not verify_password(body.password, puser.password_hash):
        raise AppError("AUTH_INVALID_CREDENTIALS", "Invalid platform administrator credentials.", status_code=401)
    puser.last_login_at = utcnow()
    log_platform_audit(db, action="PLATFORM_LOGIN", entity_type="platform_user", entity_id=puser.id, platform_user_id=puser.id, request=request)
    db.commit()
    token = create_access_token(subject=str(puser.id), realm="platform", extra_claims={"role": puser.role})
    return success_response(
        {
            "access_token": token,
            "token_type": "bearer",
            "admin": {"id": puser.id, "email": puser.email, "full_name": puser.full_name, "role": puser.role},
        },
        request,
    )


@platform_router.get("/dashboard")
def platform_dashboard(
    request: Request,
    puser: PlatformUser = Depends(get_current_platform_user),
    db: Session = Depends(get_platform_db),
):
    total_tenants = db.scalar(select(func.count(Tenant.id))) or 0
    active_tenants = db.scalar(select(func.count(Tenant.id)).where(Tenant.status == "ACTIVE")) or 0
    trial_tenants = db.scalar(select(func.count(Tenant.id)).where(Tenant.status == "TRIAL")) or 0
    suspended_tenants = db.scalar(select(func.count(Tenant.id)).where(Tenant.status == "SUSPENDED")) or 0
    new_demos = db.scalar(select(func.count(DemoRequest.id)).where(DemoRequest.status == "NEW")) or 0
    active_subs = db.scalar(select(func.count(TenantSubscription.id)).where(TenantSubscription.status == "ACTIVE")) or 0
    return success_response(
        {
            "total_tenants": total_tenants,
            "active_tenants": active_tenants,
            "trial_tenants": trial_tenants,
            "suspended_tenants": suspended_tenants,
            "new_demo_requests": new_demos,
            "active_subscriptions": active_subs,
        },
        request,
    )


@platform_router.get("/tenants")
def list_tenants(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    puser: PlatformUser = Depends(get_current_platform_user),
    db: Session = Depends(get_platform_db),
):
    total = db.scalar(select(func.count(Tenant.id))) or 0
    rows = list(db.scalars(select(Tenant).order_by(Tenant.id.desc()).offset((page - 1) * page_size).limit(page_size)))
    return paginated_response(
        [
            {
                "id": t.id,
                "public_id": t.public_id,
                "slug": t.slug,
                "name": t.name,
                "industry_type": t.industry_type,
                "status": t.status,
                "isolation_mode": t.isolation_mode,
                "primary_email": t.primary_email,
                "default_currency": t.default_currency,
                "created_at": t.created_at.isoformat(),
            }
            for t in rows
        ],
        page,
        page_size,
        total,
        request,
    )


@platform_router.post("/tenants")
def create_tenant(
    body: TenantCreateRequest,
    request: Request,
    puser: PlatformUser = Depends(get_current_platform_user),
    db: Session = Depends(get_platform_db),
):
    slug = body.slug.lower().strip()
    if db.scalar(select(Tenant).where(Tenant.slug == slug)):
        raise AppError("TENANT_DUPLICATE_SLUG", "Tenant slug is already in use.", status_code=409)
    t = Tenant(
        public_id=str(uuid.uuid4()),
        slug=slug,
        name=body.name,
        industry_type=body.industry_type,
        status="TRIAL",
        isolation_mode=body.isolation_mode,
        primary_email=body.primary_email,
        country_code=body.country_code.upper(),
        default_currency=body.default_currency.upper(),
        trial_ends_at=utcnow() + timedelta(days=14),
    )
    db.add(t)
    db.flush()
    log_platform_audit(db, action="CREATE_TENANT", entity_type="tenant", entity_id=t.id, platform_user_id=puser.id, target_tenant_id=t.id, request=request)
    db.commit()
    return success_response({"id": t.id, "slug": t.slug, "status": t.status}, request, status_code=201)


@platform_router.post("/tenants/{tenant_id}/activate")
def activate_tenant(
    tenant_id: int,
    request: Request,
    puser: PlatformUser = Depends(get_current_platform_user),
    db: Session = Depends(get_platform_db),
):
    t = db.get(Tenant, tenant_id)
    if not t:
        raise AppError("TENANT_NOT_FOUND", "Tenant not found.", status_code=404)
    t.status = "ACTIVE"
    log_platform_audit(db, action="ACTIVATE_TENANT", entity_type="tenant", entity_id=t.id, platform_user_id=puser.id, target_tenant_id=t.id, request=request)
    db.commit()
    return success_response({"id": t.id, "status": t.status}, request)


@platform_router.post("/tenants/{tenant_id}/suspend")
def suspend_tenant(
    tenant_id: int,
    request: Request,
    puser: PlatformUser = Depends(get_current_platform_user),
    db: Session = Depends(get_platform_db),
):
    t = db.get(Tenant, tenant_id)
    if not t:
        raise AppError("TENANT_NOT_FOUND", "Tenant not found.", status_code=404)
    t.status = "SUSPENDED"
    log_platform_audit(db, action="SUSPEND_TENANT", entity_type="tenant", entity_id=t.id, platform_user_id=puser.id, target_tenant_id=t.id, request=request)
    db.commit()
    return success_response({"id": t.id, "status": t.status}, request)


@platform_router.get("/plans")
def list_plans(
    request: Request,
    puser: PlatformUser = Depends(get_current_platform_user),
    db: Session = Depends(get_platform_db),
):
    rows = list(db.scalars(select(SubscriptionPlan).order_by(SubscriptionPlan.base_price.asc())))
    return success_response(
        [
            {
                "id": p.id,
                "code": p.code,
                "name": p.name,
                "billing_cycle": p.billing_cycle,
                "base_price": f"{p.base_price:.4f}",
                "currency_code": p.currency_code,
                "max_users": p.max_users,
                "max_companies": p.max_companies,
                "included_modules": p.included_modules,
                "is_active": p.is_active,
            }
            for p in rows
        ],
        request,
    )


@platform_router.post("/plans")
def create_plan(
    body: PlanCreateRequest,
    request: Request,
    puser: PlatformUser = Depends(get_current_platform_user),
    db: Session = Depends(get_platform_db),
):
    plan = SubscriptionPlan(**body.model_dump())
    db.add(plan)
    db.commit()
    return success_response({"id": plan.id, "code": plan.code, "name": plan.name}, request, status_code=201)


@platform_router.get("/demo-requests")
def list_demo_requests(
    request: Request,
    puser: PlatformUser = Depends(get_current_platform_user),
    db: Session = Depends(get_platform_db),
):
    rows = list(db.scalars(select(DemoRequest).order_by(DemoRequest.id.desc()).limit(100)))
    return success_response(
        [
            {
                "id": d.id,
                "company_name": d.company_name,
                "contact_name": d.contact_name,
                "email": d.email,
                "industry": d.industry,
                "status": d.status,
                "created_at": d.created_at.isoformat(),
            }
            for d in rows
        ],
        request,
    )


@platform_router.get("/audit-logs")
def list_platform_audits(
    request: Request,
    puser: PlatformUser = Depends(get_current_platform_user),
    db: Session = Depends(get_platform_db),
):
    rows = list(db.scalars(select(PlatformAuditLog).order_by(PlatformAuditLog.id.desc()).limit(100)))
    return success_response(
        [
            {
                "id": a.id,
                "platform_user_id": a.platform_user_id,
                "target_tenant_id": a.target_tenant_id,
                "action": a.action,
                "entity_type": a.entity_type,
                "entity_id": a.entity_id,
                "created_at": a.created_at.isoformat(),
            }
            for a in rows
        ],
        request,
    )
