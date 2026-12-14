from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Optional
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.database import get_tenant_db
from app.core.deps import AuthenticatedTenantUser, require_permission
from app.core.responses import success_response
from app.modules.inventory.service import ZERO, q4
from app.modules.projects.models import Project, ProjectDefect, ProjectTask, Timesheet

router = APIRouter(prefix="/projects", tags=["M08 - Project Management"])


def calculate_project_profitability(
    budget: Decimal, billed_revenue: Decimal, labour_cost: Decimal, expense_cost: Decimal = ZERO
) -> Dict[str, Decimal]:
    total_cost = q4(Decimal(labour_cost) + Decimal(expense_cost))
    profit = q4(Decimal(billed_revenue) - total_cost)
    margin_pct = (
        ((profit / Decimal(billed_revenue)) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if Decimal(billed_revenue) > ZERO
        else Decimal("0.00")
    )
    budget_consumed_pct = (
        ((total_cost / Decimal(budget)) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if Decimal(budget) > ZERO
        else Decimal("0.00")
    )
    return {
        "total_cost": total_cost,
        "gross_profit": profit,
        "margin_pct": margin_pct,
        "budget_consumed_pct": budget_consumed_pct,
    }


class ProjectCreate(BaseModel):
    project_code: str = Field(..., min_length=2, max_length=60)
    name: str = Field(..., min_length=2, max_length=220)
    customer_id: Optional[int] = None
    budget_amount: Decimal = Field(..., ge=0)
    billed_amount: Decimal = ZERO
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class TaskCreate(BaseModel):
    project_id: int
    title: str = Field(..., min_length=2, max_length=240)
    estimated_hours: Decimal = Decimal("0.00")
    due_date: Optional[date] = None


class TimesheetCreate(BaseModel):
    project_id: int
    employee_id: int
    work_date: date
    hours_logged: Decimal = Field(..., gt=0)
    hourly_cost_rate: Decimal = Decimal("50.0000")
    is_billable: bool = True


class DefectCreate(BaseModel):
    project_id: int
    severity: str = Field(default="MEDIUM", pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$")
    title: str = Field(..., min_length=3, max_length=240)


@router.get("")
def list_projects(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("projects:project:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(Project).where(Project.company_id == auth.company_id).order_by(Project.id.desc())))
    return success_response(
        [
            {
                "id": p.id,
                "project_code": p.project_code,
                "name": p.name,
                "budget_amount": f"{p.budget_amount:.4f}",
                "billed_amount": f"{p.billed_amount:.4f}",
                "health_status": p.health_status,
                "status": p.status,
            }
            for p in rows
        ],
        request,
    )


@router.post("")
def create_project(
    body: ProjectCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("projects:project:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    p = Project(tenant_id=auth.tenant.id, company_id=auth.company_id, **{**body.model_dump(), "project_code": body.project_code.upper()})
    db.add(p)
    db.commit()
    return success_response({"id": p.id, "project_code": p.project_code, "status": p.status}, request, status_code=201)


@router.post("/tasks")
def create_task(
    body: TaskCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("projects:project:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    t = ProjectTask(tenant_id=auth.tenant.id, **body.model_dump())
    db.add(t)
    db.commit()
    return success_response({"id": t.id, "status": t.status}, request, status_code=201)


@router.post("/timesheets")
def log_timesheet(
    body: TimesheetCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("projects:project:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    ts = Timesheet(tenant_id=auth.tenant.id, company_id=auth.company_id, **body.model_dump())
    db.add(ts)
    db.commit()
    return success_response({"id": ts.id, "hours_logged": f"{ts.hours_logged:.2f}"}, request, status_code=201)


@router.post("/defects")
def create_defect(
    body: DefectCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("projects:project:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    d = ProjectDefect(tenant_id=auth.tenant.id, company_id=auth.company_id, **body.model_dump())
    db.add(d)
    db.commit()
    return success_response({"id": d.id, "severity": d.severity, "status": d.status}, request, status_code=201)


@router.get("/dashboard")
def project_executive_dashboard(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("projects:project:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    projects = list(db.scalars(select(Project).where(Project.company_id == auth.company_id)))
    timesheets = list(db.scalars(select(Timesheet).where(Timesheet.company_id == auth.company_id, Timesheet.status == "APPROVED")))
    defects = list(db.scalars(select(ProjectDefect).where(ProjectDefect.company_id == auth.company_id)))

    tot_budget = sum((p.budget_amount for p in projects), ZERO)
    tot_hours = sum((t.hours_logged for t in timesheets), Decimal("0.00"))
    tot_labour = sum((q4(t.hours_logged * t.hourly_cost_rate) for t in timesheets), ZERO)
    crit_defects = sum(1 for d in defects if d.severity == "CRITICAL" and d.status != "RESOLVED")
    resolved_defects = sum(1 for d in defects if d.status == "RESOLVED")
    res_rate = (
        ((Decimal(resolved_defects) / Decimal(len(defects))) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if defects
        else Decimal("100.00")
    )
    return success_response(
        {
            "active_projects": sum(1 for p in projects if p.status == "ACTIVE"),
            "completed_projects": sum(1 for p in projects if p.status == "COMPLETED"),
            "total_budget": f"{q4(tot_budget):.4f}",
            "budget_consumed": f"{q4(tot_labour):.4f}",
            "hours_tracked": f"{tot_hours:.2f}",
            "critical_defects": crit_defects,
            "open_issues": sum(1 for d in defects if d.status != "RESOLVED"),
            "resolution_rate_pct": f"{res_rate:.2f}",
        },
        request,
    )
