from datetime import date
from decimal import Decimal
from typing import Optional
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.audit import log_tenant_audit
from app.core.database import get_tenant_db
from app.core.deps import AuthenticatedTenantUser, require_permission
from app.core.responses import AppError, success_response
from app.modules.crm.models import CrmLead, CrmOpportunity, Customer, SupportTicket
from app.modules.inventory.service import ZERO, q4

router = APIRouter(prefix="/crm", tags=["M09 - Complete CRM"])


class LeadCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=180)
    company_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    source: Optional[str] = "WEB"
    score: int = Field(default=50, ge=0, le=100)


class LeadConvertReq(BaseModel):
    credit_limit: Decimal = Field(default=Decimal("50000.0000"), ge=0)
    opportunity_title: Optional[str] = None
    expected_value: Decimal = ZERO


class CustomerCreate(BaseModel):
    customer_code: str = Field(..., min_length=2, max_length=60)
    customer_type: str = Field(default="CORPORATE", pattern="^(INDIVIDUAL|CORPORATE)$")
    name: str = Field(..., min_length=2, max_length=220)
    tax_id: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    credit_limit: Decimal = Field(default=ZERO, ge=0)
    payment_terms: int = 30


class OpportunityCreate(BaseModel):
    customer_id: int
    title: str = Field(..., min_length=2, max_length=220)
    stage: str = "QUALIFICATION"
    expected_value: Decimal = Field(..., ge=0)
    probability_pct: Decimal = Field(default=Decimal("25.00"), ge=0, le=100)
    expected_close: Optional[date] = None


class TicketCreate(BaseModel):
    customer_id: int
    subject: str = Field(..., min_length=3, max_length=255)
    priority: str = Field(default="MEDIUM", pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$")


@router.get("/leads")
def list_leads(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("crm:lead:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(CrmLead).where(CrmLead.company_id == auth.company_id).order_by(CrmLead.id.desc())))
    return success_response(
        [
            {
                "id": l.id,
                "lead_code": l.lead_code,
                "full_name": l.full_name,
                "company_name": l.company_name,
                "email": l.email,
                "source": l.source,
                "score": l.score,
                "status": l.status,
                "converted_customer_id": l.converted_customer_id,
            }
            for l in rows
        ],
        request,
    )


@router.post("/leads")
def create_lead(
    body: LeadCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("crm:lead:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    cnt = db.scalar(select(func.count(CrmLead.id)).where(CrmLead.company_id == auth.company_id)) or 0
    lead = CrmLead(
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        lead_code=f"LD-{cnt + 1:06d}",
        assigned_to=auth.user.id,
        **body.model_dump(),
    )
    db.add(lead)
    db.commit()
    return success_response({"id": lead.id, "lead_code": lead.lead_code, "status": lead.status}, request, status_code=201)


@router.post("/leads/{lead_id}/convert")
def convert_lead_to_customer(
    lead_id: int,
    body: LeadConvertReq,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("crm:lead:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    lead = db.scalar(select(CrmLead).where(CrmLead.id == lead_id, CrmLead.company_id == auth.company_id))
    if not lead:
        raise AppError("LEAD_NOT_FOUND", "CRM Lead not found.", status_code=404)
    if lead.status == "CONVERTED":
        raise AppError("LEAD_ALREADY_CONVERTED", "Lead has already been converted.", status_code=409)

    cnt = db.scalar(select(func.count(Customer.id)).where(Customer.company_id == auth.company_id)) or 0
    cust = Customer(
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        customer_code=f"CUST-{cnt + 1:06d}",
        customer_type="CORPORATE" if lead.company_name else "INDIVIDUAL",
        name=lead.company_name or lead.full_name,
        email=lead.email,
        phone=lead.phone,
        credit_limit=body.credit_limit,
    )
    db.add(cust)
    db.flush()

    opp_id = None
    if body.opportunity_title:
        opp = CrmOpportunity(
            tenant_id=auth.tenant.id,
            company_id=auth.company_id,
            customer_id=cust.id,
            title=body.opportunity_title,
            stage="PROPOSAL",
            expected_value=body.expected_value,
            probability_pct=Decimal("40.00"),
            owner_id=auth.user.id,
        )
        db.add(opp)
        db.flush()
        opp_id = opp.id

    lead.status = "CONVERTED"
    lead.converted_customer_id = cust.id
    log_tenant_audit(
        db,
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        module_name="crm",
        entity_type="crm_lead",
        entity_id=lead.id,
        action="CONVERT_TO_CUSTOMER",
        actor_user_id=auth.user.id,
        after_json={"customer_id": cust.id, "opportunity_id": opp_id},
        request=request,
    )
    db.commit()
    return success_response({"customer_id": cust.id, "customer_code": cust.customer_code, "opportunity_id": opp_id}, request, status_code=201)


@router.get("/customers")
def list_customers(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("crm:customer:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(Customer).where(Customer.company_id == auth.company_id).order_by(Customer.id.desc())))
    return success_response(
        [
            {
                "id": c.id,
                "customer_code": c.customer_code,
                "customer_type": c.customer_type,
                "name": c.name,
                "email": c.email,
                "credit_limit": f"{c.credit_limit:.4f}",
                "payment_terms": c.payment_terms,
                "is_active": c.is_active,
            }
            for c in rows
        ],
        request,
    )


@router.post("/customers")
def create_customer(
    body: CustomerCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("crm:customer:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    dup = db.scalar(select(Customer).where(Customer.company_id == auth.company_id, Customer.customer_code == body.customer_code.upper()))
    if dup:
        raise AppError("CUSTOMER_DUPLICATE_CODE", "Customer code already exists.", status_code=409)
    c = Customer(tenant_id=auth.tenant.id, company_id=auth.company_id, **{**body.model_dump(), "customer_code": body.customer_code.upper()})
    db.add(c)
    db.commit()
    return success_response({"id": c.id, "customer_code": c.customer_code, "name": c.name}, request, status_code=201)


@router.get("/opportunities")
def list_opportunities(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("crm:opportunity:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(CrmOpportunity).where(CrmOpportunity.company_id == auth.company_id).order_by(CrmOpportunity.id.desc())))
    return success_response(
        [
            {
                "id": o.id,
                "customer_id": o.customer_id,
                "title": o.title,
                "stage": o.stage,
                "expected_value": f"{o.expected_value:.4f}",
                "probability_pct": f"{o.probability_pct:.2f}",
                "status": o.status,
            }
            for o in rows
        ],
        request,
    )


@router.post("/opportunities")
def create_opportunity(
    body: OpportunityCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("crm:opportunity:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    opp = CrmOpportunity(tenant_id=auth.tenant.id, company_id=auth.company_id, owner_id=auth.user.id, **body.model_dump())
    db.add(opp)
    db.commit()
    return success_response({"id": opp.id, "title": opp.title, "stage": opp.stage}, request, status_code=201)


@router.get("/tickets")
def list_tickets(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("crm:ticket:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(SupportTicket).where(SupportTicket.company_id == auth.company_id).order_by(SupportTicket.id.desc())))
    return success_response(
        [
            {
                "id": t.id,
                "ticket_number": t.ticket_number,
                "customer_id": t.customer_id,
                "subject": t.subject,
                "priority": t.priority,
                "status": t.status,
            }
            for t in rows
        ],
        request,
    )


@router.post("/tickets")
def create_ticket(
    body: TicketCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("crm:ticket:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    cnt = db.scalar(select(func.count(SupportTicket.id)).where(SupportTicket.company_id == auth.company_id)) or 0
    t = SupportTicket(
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        ticket_number=f"TKT-{cnt + 1:06d}",
        **body.model_dump(),
    )
    db.add(t)
    db.commit()
    return success_response({"id": t.id, "ticket_number": t.ticket_number, "status": t.status}, request, status_code=201)


@router.get("/dashboard")
def crm_dashboard(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("crm:lead:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    open_leads = db.scalar(select(func.count(CrmLead.id)).where(CrmLead.company_id == auth.company_id, CrmLead.status.in_(["NEW", "CONTACTED", "QUALIFIED"]))) or 0
    total_customers = db.scalar(select(func.count(Customer.id)).where(Customer.company_id == auth.company_id)) or 0
    open_opps = list(db.scalars(select(CrmOpportunity).where(CrmOpportunity.company_id == auth.company_id, CrmOpportunity.status == "OPEN")))
    pipeline = sum((o.expected_value for o in open_opps), ZERO)
    weighted = sum((q4(o.expected_value * (o.probability_pct / Decimal("100"))) for o in open_opps), ZERO)
    open_tickets = db.scalar(select(func.count(SupportTicket.id)).where(SupportTicket.company_id == auth.company_id, SupportTicket.status.in_(["OPEN", "IN_PROGRESS", "ESCALATED"]))) or 0
    return success_response(
        {
            "open_leads": open_leads,
            "total_customers": total_customers,
            "pipeline_value": f"{q4(pipeline):.4f}",
            "weighted_forecast": f"{q4(weighted):.4f}",
            "open_tickets": open_tickets,
        },
        request,
    )
