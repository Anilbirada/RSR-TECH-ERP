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


INDUSTRY_TEMPLATES = {
    "MANUFACTURING": {
        "code": "MANUFACTURING",
        "name": "Manufacturing",
        "description": "Discrete & process manufacturing with multi-level BOM, MRP shortages, shop floor & QC.",
        "priority_modules": ["Manufacturing", "Inventory & Warehouse", "Procurement & Purchase", "Finance & Accounting"],
        "terminology": {"item": "Material / Component", "order": "Production Order", "site": "Plant / Shop Floor"},
        "default_workflows": ["PR > 25,000 Manager Approval", "Production Release Material Check", "GRN 3-Way Match"],
    },
    "RETAIL": {
        "code": "RETAIL",
        "name": "Retail",
        "description": "Multi-store retail operations with fast SKU turnover, reorder alerts, pricing & daily cash/bank.",
        "priority_modules": ["Sales Management", "Inventory & Warehouse", "CRM", "Finance & Accounting"],
        "terminology": {"item": "SKU / Merchandise", "order": "Store Order", "site": "Store / Outlet"},
        "default_workflows": ["Low-Stock Auto Reorder", "Discount Threshold Approval", "Daily Cash Reconciliation"],
    },
    "WHOLESALE": {
        "code": "WHOLESALE",
        "name": "Wholesale",
        "description": "Bulk B2B trading, customer credit limits, price tiers, multi-warehouse stock & AR ageing.",
        "priority_modules": ["Sales Management", "Procurement & Purchase", "Inventory & Warehouse", "Finance & Accounting"],
        "terminology": {"item": "Trade Product", "order": "Bulk Sales Order", "site": "Distribution Warehouse"},
        "default_workflows": ["Credit Limit Override Approval", "Bulk PO Approval", "Delivery Note Verification"],
    },
    "DISTRIBUTION": {
        "code": "DISTRIBUTION",
        "name": "Distribution",
        "description": "Multi-warehouse transfer routing, dispatch orders, batch/FEFO expiry & landed cost tracking.",
        "priority_modules": ["Inventory & Warehouse", "Sales Management", "Procurement & Purchase", "Finance & Accounting"],
        "terminology": {"item": "Stock Item", "order": "Dispatch Order", "site": "Regional Hub"},
        "default_workflows": ["Inter-Warehouse Transfer Approval", "FEFO Batch Allocation", "Freight Landed Cost Posting"],
    },
    "CONSTRUCTION": {
        "code": "CONSTRUCTION",
        "name": "Construction",
        "description": "Project-centric budgets, site material procurement, milestone billing & subcontractor tracking.",
        "priority_modules": ["Projects", "Procurement & Purchase", "Inventory & Warehouse", "Finance & Accounting"],
        "terminology": {"item": "Site Material", "order": "Site Requisition", "site": "Job Site"},
        "default_workflows": ["Site Budget Variance Approval", "Milestone Sign-off", "Vendor Bill 3-Way Match"],
    },
    "IT_SERVICES": {
        "code": "IT_SERVICES",
        "name": "IT & Software Services",
        "description": "Client projects, sprint milestones, billable timesheets, CRM pipeline & recurring invoices.",
        "priority_modules": ["Projects", "CRM", "Sales Management", "HR & Payroll"],
        "terminology": {"item": "Service / Deliverable", "order": "Statement of Work", "site": "Delivery Center"},
        "default_workflows": ["Timesheet Weekly Approval", "Expense Reimbursement Approval", "Deal Discount Approval"],
    },
    "HEALTHCARE": {
        "code": "HEALTHCARE",
        "name": "Healthcare",
        "description": "Strict batch/expiry (FEFO) medical inventory, shift rosters, compliance audits & asset register.",
        "priority_modules": ["Inventory & Warehouse", "HR & Payroll", "Procurement & Purchase", "Finance & Accounting"],
        "terminology": {"item": "Medical Supply / Consumable", "order": "Department Requisition", "site": "Facility / Clinic"},
        "default_workflows": ["Expiry Quarantine Alert", "Shift Roster Approval", "Capital Equipment Approval"],
    },
    "EDUCATION": {
        "code": "EDUCATION",
        "name": "Education",
        "description": "Department budgets, faculty HR & payroll, fixed asset tracking & fee/grant accounting.",
        "priority_modules": ["Finance & Accounting", "HR & Payroll", "Projects", "Administration & RBAC"],
        "terminology": {"item": "Resource / Program", "order": "Department Request", "site": "Campus"},
        "default_workflows": ["Department Budget Approval", "Faculty Leave Approval", "Procurement Tender Review"],
    },
    "HOSPITALITY": {
        "code": "HOSPITALITY",
        "name": "Hospitality",
        "description": "Multi-branch operations, perishable stock FEFO, shift & overtime payroll & vendor purchasing.",
        "priority_modules": ["Inventory & Warehouse", "Procurement & Purchase", "HR & Payroll", "Finance & Accounting"],
        "terminology": {"item": "Supply / F&B Item", "order": "Property Requisition", "site": "Property / Branch"},
        "default_workflows": ["Daily Purchase Approval", "Shift Overtime Approval", "Branch P&L Review"],
    },
    "LOGISTICS": {
        "code": "LOGISTICS",
        "name": "Logistics",
        "description": "Warehouse hubs, stock transfers, transporter dispatch, fleet fixed assets & invoice billing.",
        "priority_modules": ["Inventory & Warehouse", "Sales Management", "Finance & Accounting", "Projects"],
        "terminology": {"item": "Cargo / Consignment", "order": "Dispatch Order", "site": "Hub / Terminal"},
        "default_workflows": ["Hub Transfer Authorization", "Freight Invoice Approval", "Asset Maintenance Check"],
    },
    "PROFESSIONAL_SERVICES": {
        "code": "PROFESSIONAL_SERVICES",
        "name": "Professional Services",
        "description": "Client engagements, CRM opportunities, timesheets, project profitability & payroll.",
        "priority_modules": ["Projects", "CRM", "Finance & Accounting", "HR & Payroll"],
        "terminology": {"item": "Advisory Service", "order": "Client Engagement", "site": "Practice Office"},
        "default_workflows": ["Engagement Budget Approval", "Timesheet Billing Approval", "Leave & Expense Approval"],
    },
}


class IndustryTemplateApplyReq(BaseModel):
    template_code: str = Field(..., min_length=2, max_length=40)


@router.get("/work-centre")
def unified_work_centre(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("admin:approval:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    """Unified Work & Approval Centre aggregating approvals, tasks, production exceptions, and recent activity."""
    from app.modules.administration.models import ApprovalRequest
    from app.modules.hr_payroll.models import LeaveApplication
    from app.modules.manufacturing.models import ProductionException
    from app.modules.projects.models import Project, ProjectTask

    cid = auth.company_id
    approvals = list(
        db.scalars(
            select(ApprovalRequest)
            .where(ApprovalRequest.company_id == cid)
            .order_by(ApprovalRequest.id.desc())
            .limit(30)
        )
    )
    tasks = list(
        db.scalars(
            select(ProjectTask)
            .join(Project, Project.id == ProjectTask.project_id)
            .where(Project.company_id == cid)
            .order_by(ProjectTask.id.desc())
            .limit(20)
        )
    )
    exceptions = list(
        db.scalars(
            select(ProductionException)
            .where(ProductionException.company_id == cid, ProductionException.status != "RESOLVED")
            .order_by(ProductionException.id.desc())
            .limit(20)
        )
    )
    pending_leaves = list(
        db.scalars(
            select(LeaveApplication)
            .where(LeaveApplication.company_id == cid, LeaveApplication.status == "PENDING")
            .order_by(LeaveApplication.id.desc())
            .limit(20)
        )
    )
    recent_logs = list(
        db.scalars(
            select(AuditLog)
            .where(AuditLog.company_id == cid)
            .order_by(AuditLog.id.desc())
            .limit(15)
        )
    )

    pending_approvals = [a for a in approvals if a.status == "PENDING"]
    completed_approvals = [a for a in approvals if a.status != "PENDING"]

    return success_response(
        {
            "summary": {
                "pending_approvals": len(pending_approvals),
                "open_tasks": sum(1 for t in tasks if t.status != "DONE"),
                "open_exceptions": len(exceptions),
                "pending_leaves": len(pending_leaves),
                "completed_items": len(completed_approvals) + sum(1 for t in tasks if t.status == "DONE"),
            },
            "approvals": [
                {
                    "id": a.id,
                    "document_type": a.document_type,
                    "document_id": a.document_id,
                    "status": a.status,
                    "remarks": a.remarks,
                }
                for a in approvals
            ],
            "tasks": [
                {
                    "id": t.id,
                    "project_id": t.project_id,
                    "title": t.title,
                    "status": t.status,
                    "due_date": t.due_date.isoformat() if t.due_date else None,
                }
                for t in tasks
            ],
            "exceptions": [
                {
                    "id": e.id,
                    "severity": e.severity,
                    "category": e.category,
                    "title": e.title,
                    "status": e.status,
                }
                for e in exceptions
            ],
            "pending_leaves": [
                {
                    "id": lv.id,
                    "employee_id": lv.employee_id,
                    "start_date": lv.start_date.isoformat(),
                    "end_date": lv.end_date.isoformat(),
                    "days": f"{lv.total_days:.2f}",
                    "status": lv.status,
                }
                for lv in pending_leaves
            ],
            "recent_activity": [
                {
                    "id": lg.id,
                    "module_name": lg.module_name,
                    "entity_type": lg.entity_type,
                    "action": lg.action,
                    "created_at": lg.created_at.isoformat(),
                }
                for lg in recent_logs
            ],
        },
        request,
    )


@router.get("/industry-templates")
def list_industry_templates(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("admin:approval:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    from app.modules.organisation.models import Company

    company = db.scalar(select(Company).where(Company.id == auth.company_id))
    active_code = None
    if company and isinstance(company.settings_json, dict):
        active_code = company.settings_json.get("industry_template")
    return success_response(
        {"active_template": active_code, "templates": list(INDUSTRY_TEMPLATES.values())},
        request,
    )


@router.post("/industry-template")
def apply_industry_template(
    body: IndustryTemplateApplyReq,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("admin:approval:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    from app.modules.organisation.models import Company

    code = body.template_code.upper().strip()
    if code not in INDUSTRY_TEMPLATES:
        raise AppError("INVALID_INDUSTRY_TEMPLATE", f"Unknown industry template '{code}'.", status_code=422)
    company = db.scalar(select(Company).where(Company.id == auth.company_id))
    if not company:
        raise AppError("COMPANY_NOT_FOUND", "Active company not found.", status_code=404)

    settings = dict(company.settings_json) if isinstance(company.settings_json, dict) else {}
    settings["industry_template"] = code
    settings["industry_config"] = INDUSTRY_TEMPLATES[code]
    company.settings_json = settings
    log_tenant_audit(
        db,
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        module_name="administration",
        entity_type="company",
        entity_id=company.id,
        action="APPLY_INDUSTRY_TEMPLATE",
        actor_user_id=auth.user.id,
        after_json={"industry_template": code},
        request=request,
    )
    db.commit()
    return success_response({"active_template": code, "config": INDUSTRY_TEMPLATES[code]}, request)


class CsvImportReq(BaseModel):
    csv_text: str = Field(..., min_length=5)
    dry_run: bool = False


@router.post("/import/{entity_type}")
def import_master_csv(
    entity_type: str,
    body: CsvImportReq,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("admin:approval:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    """Validate and bulk-import master data CSV (products, customers, suppliers) into MySQL with duplicate & error reporting."""
    import csv
    import io
    from decimal import Decimal, InvalidOperation
    from app.modules.crm.models import Customer
    from app.modules.inventory.models import Product, UnitOfMeasurement
    from app.modules.procurement.models import Supplier

    etype = entity_type.lower().strip()
    if etype not in ("products", "customers", "suppliers"):
        raise AppError("IMPORT_UNSUPPORTED_ENTITY", "Supported import types: products, customers, suppliers.", status_code=422)

    reader = csv.DictReader(io.StringIO(body.csv_text.strip()))
    if not reader.fieldnames:
        raise AppError("IMPORT_EMPTY_CSV", "CSV header row is missing.", status_code=422)

    errors: List[dict] = []
    valid_rows: List[dict] = []
    seen_codes: set[str] = set()

    for idx, raw in enumerate(reader, start=2):
        row = {k.strip().lower(): (v.strip() if isinstance(v, str) else "") for k, v in raw.items() if k}
        if etype == "products":
            sku = row.get("sku", "").upper()
            name = row.get("name", "")
            if not sku or not name:
                errors.append({"row": idx, "reason": "Missing required 'sku' or 'name'."})
                continue
            if sku in seen_codes:
                errors.append({"row": idx, "reason": f"Duplicate SKU '{sku}' in upload."})
                continue
            try:
                cost = Decimal(row.get("purchase_cost") or "0")
                price = Decimal(row.get("selling_price") or "0")
                reorder = Decimal(row.get("reorder_level") or "0")
            except InvalidOperation:
                errors.append({"row": idx, "reason": "Invalid decimal in purchase_cost, selling_price, or reorder_level."})
                continue
            if db.scalar(select(Product).where(Product.company_id == auth.company_id, Product.sku == sku)):
                errors.append({"row": idx, "reason": f"SKU '{sku}' already exists in MySQL."})
                continue
            seen_codes.add(sku)
            valid_rows.append({"sku": sku, "name": name, "product_type": (row.get("product_type") or "GOODS").upper(), "purchase_cost": cost, "selling_price": price, "reorder_level": reorder})
        elif etype == "customers":
            code = row.get("code", "").upper()
            name = row.get("name", "")
            if not code or not name:
                errors.append({"row": idx, "reason": "Missing required 'code' or 'name'."})
                continue
            if code in seen_codes or db.scalar(select(Customer).where(Customer.company_id == auth.company_id, Customer.customer_code == code)):
                errors.append({"row": idx, "reason": f"Duplicate customer code '{code}'."})
                continue
            seen_codes.add(code)
            valid_rows.append({"customer_code": code, "name": name, "customer_type": (row.get("customer_type") or "CORPORATE").upper()})
        elif etype == "suppliers":
            code = row.get("code", "").upper()
            name = row.get("name", "")
            if not code or not name:
                errors.append({"row": idx, "reason": "Missing required 'code' or 'name'."})
                continue
            if code in seen_codes or db.scalar(select(Supplier).where(Supplier.company_id == auth.company_id, Supplier.supplier_code == code)):
                errors.append({"row": idx, "reason": f"Duplicate supplier code '{code}'."})
                continue
            seen_codes.add(code)
            valid_rows.append({"supplier_code": code, "company_name": name})

    imported_count = 0
    if not body.dry_run and valid_rows:
        default_uom = None
        if etype == "products":
            default_uom = db.scalar(select(UnitOfMeasurement).where(UnitOfMeasurement.code == "PCS"))
            if not default_uom:
                default_uom = UnitOfMeasurement(tenant_id=auth.tenant.id, code="PCS", name="Pieces")
                db.add(default_uom)
                db.flush()
        for item in valid_rows:
            if etype == "products":
                db.add(Product(tenant_id=auth.tenant.id, company_id=auth.company_id, uom_id=default_uom.id, **item))
            elif etype == "customers":
                db.add(Customer(tenant_id=auth.tenant.id, company_id=auth.company_id, **item))
            elif etype == "suppliers":
                db.add(Supplier(tenant_id=auth.tenant.id, company_id=auth.company_id, **item))
            imported_count += 1
        log_tenant_audit(
            db,
            tenant_id=auth.tenant.id,
            company_id=auth.company_id,
            module_name="administration",
            entity_type=f"csv_import_{etype}",
            entity_id=auth.company_id,
            action="BULK_IMPORT",
            actor_user_id=auth.user.id,
            after_json={"imported": imported_count, "errors": len(errors)},
            request=request,
        )
        db.commit()

    return success_response(
        {
            "entity_type": etype,
            "dry_run": body.dry_run,
            "valid_count": len(valid_rows),
            "imported_count": imported_count,
            "error_count": len(errors),
            "errors": errors,
        },
        request,
    )
