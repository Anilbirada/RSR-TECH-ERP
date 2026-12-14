from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.audit import log_tenant_audit
from app.core.database import get_tenant_db
from app.core.deps import AuthenticatedTenantUser, require_permission
from app.core.responses import AppError, paginated_response, success_response
from app.core.security import hash_password
from app.modules.administration.models import AuditLog, Permission, Role, RolePermission, User, UserRole

router = APIRouter(prefix="/admin", tags=["M10 - Administration & RBAC"])


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=160)
    password: str = Field(..., min_length=10, max_length=128)
    default_company_id: Optional[int] = None


class RoleCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=64)
    name: str = Field(..., min_length=2, max_length=120)
    permission_codes: List[str] = Field(default_factory=list)


class UserRoleAssign(BaseModel):
    user_id: int
    role_id: int
    scope_type: str = Field(default="COMPANY")
    company_id: Optional[int] = None
    branch_id: Optional[int] = None
    department_id: Optional[int] = None


@router.get("/users")
def list_users(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    auth: AuthenticatedTenantUser = Depends(require_permission("admin:user:read")),
    db: Session = Depends(get_tenant_db),
):
    stmt = select(User)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = list(db.scalars(stmt.order_by(User.id.asc()).offset((page - 1) * page_size).limit(page_size)))
    return paginated_response(
        [
            {
                "id": u.id,
                "email": u.email,
                "full_name": u.full_name,
                "is_active": u.is_active,
                "mfa_enabled": u.mfa_enabled,
                "default_company_id": u.default_company_id,
                "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            }
            for u in rows
        ],
        page,
        page_size,
        total,
        request,
    )


@router.post("/users")
def create_user(
    body: UserCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("admin:user:write")),
    db: Session = Depends(get_tenant_db),
):
    dup = db.scalar(select(User).where(User.email == body.email.lower().strip()))
    if dup:
        raise AppError("USER_DUPLICATE_EMAIL", "A user with this email already exists in this tenant.", status_code=409)
    u = User(
        tenant_id=auth.tenant.id,
        email=body.email.lower().strip(),
        full_name=body.full_name,
        password_hash=hash_password(body.password),
        default_company_id=body.default_company_id,
    )
    db.add(u)
    db.flush()
    log_tenant_audit(
        db,
        tenant_id=auth.tenant.id,
        module_name="administration",
        entity_type="user",
        entity_id=u.id,
        action="CREATE",
        actor_user_id=auth.user.id,
        after_json={"email": u.email, "full_name": u.full_name},
        request=request,
    )
    db.commit()
    return success_response({"id": u.id, "email": u.email, "full_name": u.full_name}, request, status_code=201)


@router.get("/permissions")
def list_permissions(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("admin:role:read")),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(Permission).order_by(Permission.module_name.asc(), Permission.code.asc())))
    return success_response(
        [{"id": p.id, "code": p.code, "module_name": p.module_name, "description": p.description} for p in rows],
        request,
    )


@router.get("/roles")
def list_roles(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("admin:role:read")),
    db: Session = Depends(get_tenant_db),
):
    roles = list(db.scalars(select(Role).order_by(Role.id.asc())))
    result = []
    for r in roles:
        pcodes = list(
            db.scalars(
                select(Permission.code)
                .join(RolePermission, RolePermission.permission_id == Permission.id)
                .where(RolePermission.role_id == r.id)
            )
        )
        result.append({"id": r.id, "code": r.code, "name": r.name, "is_system": r.is_system, "permissions": pcodes})
    return success_response(result, request)


@router.post("/roles")
def create_role(
    body: RoleCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("admin:role:write")),
    db: Session = Depends(get_tenant_db),
):
    dup = db.scalar(select(Role).where(Role.code == body.code.upper()))
    if dup:
        raise AppError("ROLE_DUPLICATE_CODE", "Role code already exists.", status_code=409)
    role = Role(tenant_id=auth.tenant.id, code=body.code.upper(), name=body.name)
    db.add(role)
    db.flush()
    if body.permission_codes:
        perms = list(db.scalars(select(Permission).where(Permission.code.in_(body.permission_codes))))
        for p in perms:
            db.add(RolePermission(role_id=role.id, permission_id=p.id))
    log_tenant_audit(
        db,
        tenant_id=auth.tenant.id,
        module_name="administration",
        entity_type="role",
        entity_id=role.id,
        action="CREATE",
        actor_user_id=auth.user.id,
        after_json={"code": role.code, "permissions": body.permission_codes},
        request=request,
    )
    db.commit()
    return success_response({"id": role.id, "code": role.code, "name": role.name}, request, status_code=201)


@router.post("/user-roles")
def assign_user_role(
    body: UserRoleAssign,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("admin:role:write")),
    db: Session = Depends(get_tenant_db),
):
    user = db.scalar(select(User).where(User.id == body.user_id))
    role = db.scalar(select(Role).where(Role.id == body.role_id))
    if not user or not role:
        raise AppError("NOT_FOUND", "User or Role not found in this tenant.", status_code=404)
    ur = UserRole(
        tenant_id=auth.tenant.id,
        user_id=body.user_id,
        role_id=body.role_id,
        scope_type=body.scope_type,
        company_id=body.company_id,
        branch_id=body.branch_id,
        department_id=body.department_id,
    )
    db.add(ur)
    db.flush()
    log_tenant_audit(
        db,
        tenant_id=auth.tenant.id,
        company_id=body.company_id,
        module_name="administration",
        entity_type="user_role",
        entity_id=ur.id,
        action="ASSIGN_ROLE",
        actor_user_id=auth.user.id,
        after_json={"user_id": body.user_id, "role_id": body.role_id, "scope_type": body.scope_type},
        request=request,
    )
    db.commit()
    return success_response({"id": ur.id, "scope_type": ur.scope_type}, request, status_code=201)


@router.get("/audit-logs")
def list_audit_logs(
    request: Request,
    module_name: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    auth: AuthenticatedTenantUser = Depends(require_permission("admin:audit:read")),
    db: Session = Depends(get_tenant_db),
):
    stmt = select(AuditLog)
    if module_name:
        stmt = stmt.where(AuditLog.module_name == module_name)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = list(db.scalars(stmt.order_by(AuditLog.id.desc()).offset((page - 1) * page_size).limit(page_size)))
    return paginated_response(
        [
            {
                "id": a.id,
                "company_id": a.company_id,
                "actor_user_id": a.actor_user_id,
                "actor_type": a.actor_type,
                "module_name": a.module_name,
                "entity_type": a.entity_type,
                "entity_id": a.entity_id,
                "action": a.action,
                "after_json": a.after_json,
                "ip_address": a.ip_address,
                "created_at": a.created_at.isoformat(),
            }
            for a in rows
        ],
        page,
        page_size,
        total,
        request,
    )


class ApprovalPolicyCreate(BaseModel):
    module_name: str = Field(..., min_length=2, max_length=60)
    document_type: str = Field(..., min_length=2, max_length=60)
    min_amount: str = "0.0000"
    steps_json: List[dict]


class ApprovalRequestCreate(BaseModel):
    policy_id: int
    document_type: str = Field(..., min_length=2, max_length=60)
    document_id: int
    remarks: Optional[str] = None


class ApprovalDecisionReq(BaseModel):
    decision: str = Field(..., pattern="^(APPROVED|REJECTED)$")
    remarks: Optional[str] = None


class IntegrationConfigCreate(BaseModel):
    provider_type: str = Field(..., pattern="^(SMTP|WHATSAPP|SMS|PAYMENT_GATEWAY|GST_EINVOICE|META_LEAD_ADS|TELEPHONY|WEBHOOK)$")
    provider_name: str = Field(..., min_length=2, max_length=80)
    config_payload: dict


@router.get("/approval-policies")
def list_approval_policies(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("admin:approval:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    from app.modules.administration.models import ApprovalPolicy
    rows = list(db.scalars(select(ApprovalPolicy).where(ApprovalPolicy.company_id == auth.company_id)))
    return success_response(
        [{"id": p.id, "module_name": p.module_name, "document_type": p.document_type, "min_amount": p.min_amount, "steps_json": p.steps_json, "is_active": p.is_active} for p in rows],
        request,
    )


@router.post("/approval-policies")
def create_approval_policy(
    body: ApprovalPolicyCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("admin:approval:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    from app.modules.administration.models import ApprovalPolicy
    pol = ApprovalPolicy(tenant_id=auth.tenant.id, company_id=auth.company_id, **body.model_dump())
    db.add(pol)
    db.commit()
    return success_response({"id": pol.id, "document_type": pol.document_type}, request, status_code=201)


@router.get("/approval-requests")
def list_approval_requests(
    request: Request,
    status: Optional[str] = None,
    auth: AuthenticatedTenantUser = Depends(require_permission("admin:approval:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    from app.modules.administration.models import ApprovalRequest
    stmt = select(ApprovalRequest).where(ApprovalRequest.company_id == auth.company_id)
    if status:
        stmt = stmt.where(ApprovalRequest.status == status.upper())
    rows = list(db.scalars(stmt.order_by(ApprovalRequest.id.desc())))
    return success_response(
        [{"id": r.id, "document_type": r.document_type, "document_id": r.document_id, "status": r.status, "remarks": r.remarks} for r in rows],
        request,
    )


@router.post("/approval-requests")
def submit_approval_request(
    body: ApprovalRequestCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("admin:approval:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    from app.modules.administration.models import ApprovalRequest
    req_row = ApprovalRequest(
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        requested_by=auth.user.id,
        **body.model_dump(),
    )
    db.add(req_row)
    db.commit()
    return success_response({"id": req_row.id, "status": req_row.status}, request, status_code=201)


@router.post("/approval-requests/{req_id}/decide")
def decide_approval_request(
    req_id: int,
    body: ApprovalDecisionReq,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("admin:approval:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    from app.core.database import utcnow
    from app.modules.administration.models import ApprovalRequest
    req_row = db.scalar(select(ApprovalRequest).where(ApprovalRequest.id == req_id, ApprovalRequest.company_id == auth.company_id))
    if not req_row or req_row.status != "PENDING":
        raise AppError("APPROVAL_INVALID_STATE", "Pending approval request not found.", status_code=409)
    req_row.status = body.decision
    req_row.decided_by = auth.user.id
    req_row.decided_at = utcnow()
    req_row.remarks = body.remarks
    log_tenant_audit(
        db,
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        module_name="administration",
        entity_type="approval_request",
        entity_id=req_row.id,
        action=f"DECIDE_{body.decision}",
        actor_user_id=auth.user.id,
        request=request,
    )
    db.commit()
    return success_response({"id": req_row.id, "status": req_row.status}, request)


@router.get("/integrations")
def list_integrations(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("admin:integration:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    from app.modules.administration.models import IntegrationConfig
    rows = list(db.scalars(select(IntegrationConfig).where(IntegrationConfig.company_id == auth.company_id)))
    # Never expose decrypted secrets in API responses
    return success_response(
        [{"id": i.id, "provider_type": i.provider_type, "provider_name": i.provider_name, "is_active": i.is_active, "secrets_configured": True} for i in rows],
        request,
    )


@router.post("/integrations")
def save_integration(
    body: IntegrationConfigCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("admin:integration:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    import json
    from app.core.security import encrypt_secret
    from app.modules.administration.models import IntegrationConfig
    enc = encrypt_secret(json.dumps(body.config_payload))
    cfg = IntegrationConfig(
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        provider_type=body.provider_type,
        provider_name=body.provider_name,
        config_json_enc=enc,
    )
    db.add(cfg)
    db.commit()
    return success_response({"id": cfg.id, "provider_type": cfg.provider_type, "provider_name": cfg.provider_name}, request, status_code=201)
