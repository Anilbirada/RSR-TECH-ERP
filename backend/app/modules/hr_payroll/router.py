from datetime import date
from decimal import Decimal
from typing import Optional
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.database import get_tenant_db, utcnow
from app.core.deps import AuthenticatedTenantUser, require_permission
from app.core.responses import AppError, success_response
from app.modules.hr_payroll.models import AttendanceLog, Employee, LeaveApplication, PayrollRun, Payslip
from app.modules.hr_payroll.service import HrPayrollService
from app.modules.inventory.service import ZERO

router = APIRouter(prefix="/hr", tags=["M02 - HR & Payroll"])


class EmployeeCreate(BaseModel):
    employee_code: str = Field(..., min_length=2, max_length=50)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    department_id: Optional[int] = None
    designation: Optional[str] = None
    date_of_joining: date
    base_salary: Decimal = Field(..., ge=0)
    allowances: Decimal = Field(default=ZERO, ge=0)
    tax_deduction_pct: Decimal = Field(default=Decimal("10.0000"), ge=0, le=60)


class AttendanceClockReq(BaseModel):
    employee_id: int
    attendance_date: date
    work_mode: str = Field(default="OFFICE", pattern="^(OFFICE|WFH|FIELD|BIOMETRIC)$")
    status: str = Field(default="PRESENT", pattern="^(PRESENT|ABSENT|HALF_DAY|ON_LEAVE|LATE)$")
    overtime_mins: int = Field(default=0, ge=0, le=720)


class LeaveCreateReq(BaseModel):
    employee_id: int
    leave_type_code: str = Field(..., min_length=2, max_length=40)
    start_date: date
    end_date: date
    total_days: Decimal = Field(..., gt=0)
    is_unpaid_lop: bool = False


class PayrollPrepareReq(BaseModel):
    payroll_month: str = Field(..., pattern=r"^\d{4}-\d{2}$")


class PayrollPostReq(BaseModel):
    posting_date: date


@router.get("/employees")
def list_employees(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("hr:employee:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(Employee).where(Employee.company_id == auth.company_id).order_by(Employee.id.desc())))
    return success_response(
        [
            {
                "id": e.id,
                "employee_code": e.employee_code,
                "full_name": f"{e.first_name} {e.last_name}",
                "email": e.email,
                "designation": e.designation,
                "base_salary": f"{e.base_salary:.4f}",
                "allowances": f"{e.allowances:.4f}",
                "employment_status": e.employment_status,
            }
            for e in rows
        ],
        request,
    )


@router.post("/employees")
def create_employee(
    body: EmployeeCreate,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("hr:employee:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    dup = db.scalar(select(Employee).where(Employee.company_id == auth.company_id, Employee.employee_code == body.employee_code.upper()))
    if dup:
        raise AppError("EMPLOYEE_DUPLICATE_CODE", "Employee code already exists in this company.", status_code=409)
    emp = Employee(tenant_id=auth.tenant.id, company_id=auth.company_id, **{**body.model_dump(), "employee_code": body.employee_code.upper()})
    db.add(emp)
    db.commit()
    return success_response({"id": emp.id, "employee_code": emp.employee_code}, request, status_code=201)


@router.get("/attendance")
def list_attendance(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("hr:attendance:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(AttendanceLog).where(AttendanceLog.company_id == auth.company_id).order_by(AttendanceLog.attendance_date.desc()).limit(100)))
    return success_response(
        [
            {
                "id": a.id,
                "employee_id": a.employee_id,
                "attendance_date": a.attendance_date.isoformat(),
                "work_mode": a.work_mode,
                "status": a.status,
                "overtime_mins": a.overtime_mins,
            }
            for a in rows
        ],
        request,
    )


@router.post("/attendance/clock")
def record_attendance(
    body: AttendanceClockReq,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("hr:attendance:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    existing = db.scalar(
        select(AttendanceLog).where(
            AttendanceLog.company_id == auth.company_id,
            AttendanceLog.employee_id == body.employee_id,
            AttendanceLog.attendance_date == body.attendance_date,
        )
    )
    if existing:
        existing.clock_out = utcnow()
        existing.overtime_mins = body.overtime_mins
        existing.status = body.status
        db.commit()
        return success_response({"id": existing.id, "status": existing.status, "action": "CLOCK_OUT"}, request)

    log = AttendanceLog(
        tenant_id=auth.tenant.id,
        company_id=auth.company_id,
        clock_in=utcnow(),
        **body.model_dump(),
    )
    db.add(log)
    db.commit()
    return success_response({"id": log.id, "status": log.status, "action": "CLOCK_IN"}, request, status_code=201)


@router.get("/leaves")
def list_leaves(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("hr:leave:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(LeaveApplication).where(LeaveApplication.company_id == auth.company_id).order_by(LeaveApplication.id.desc())))
    return success_response(
        [
            {
                "id": l.id,
                "employee_id": l.employee_id,
                "leave_type_code": l.leave_type_code,
                "start_date": l.start_date.isoformat(),
                "end_date": l.end_date.isoformat(),
                "total_days": f"{l.total_days:.2f}",
                "is_unpaid_lop": l.is_unpaid_lop,
                "status": l.status,
            }
            for l in rows
        ],
        request,
    )


@router.post("/leaves")
def apply_leave(
    body: LeaveCreateReq,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("hr:leave:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    lv = LeaveApplication(tenant_id=auth.tenant.id, company_id=auth.company_id, **body.model_dump())
    db.add(lv)
    db.commit()
    return success_response({"id": lv.id, "status": lv.status}, request, status_code=201)


@router.post("/leaves/{leave_id}/approve")
def approve_leave(
    leave_id: int,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("hr:leave:approve", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    lv = db.scalar(select(LeaveApplication).where(LeaveApplication.id == leave_id, LeaveApplication.company_id == auth.company_id))
    if not lv:
        raise AppError("LEAVE_NOT_FOUND", "Leave application not found.", status_code=404)
    lv.status = "APPROVED"
    lv.approved_by = auth.user.id
    db.commit()
    return success_response({"id": lv.id, "status": lv.status}, request)


@router.get("/payroll-runs")
def list_payroll_runs(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("hr:payroll:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    rows = list(db.scalars(select(PayrollRun).where(PayrollRun.company_id == auth.company_id).order_by(PayrollRun.payroll_month.desc())))
    return success_response(
        [
            {
                "id": r.id,
                "payroll_month": r.payroll_month,
                "total_gross": f"{r.total_gross:.4f}",
                "total_deductions": f"{r.total_deductions:.4f}",
                "total_net": f"{r.total_net:.4f}",
                "status": r.status,
                "journal_entry_id": r.journal_entry_id,
            }
            for r in rows
        ],
        request,
    )


@router.post("/payroll-runs/prepare")
def prepare_payroll(
    body: PayrollPrepareReq,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("hr:payroll:write", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    run = HrPayrollService.prepare_payroll_run(db, auth.tenant.id, auth.company_id, body.payroll_month)
    db.commit()
    return success_response(
        {"id": run.id, "payroll_month": run.payroll_month, "total_gross": f"{run.total_gross:.4f}", "total_net": f"{run.total_net:.4f}", "status": run.status},
        request,
        status_code=201,
    )


@router.post("/payroll-runs/{run_id}/post")
def post_payroll(
    run_id: int,
    body: PayrollPostReq,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("hr:payroll:approve", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    run = HrPayrollService.approve_and_post_payroll(db, auth.tenant.id, auth.company_id, run_id, body.posting_date, auth.user.id, request)
    db.commit()
    return success_response({"id": run.id, "status": run.status, "journal_entry_id": run.journal_entry_id}, request)


@router.get("/dashboard")
def hr_dashboard(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(require_permission("hr:employee:read", require_company=True)),
    db: Session = Depends(get_tenant_db),
):
    today = utcnow().date()
    total_emp = db.scalar(select(func.count(Employee.id)).where(Employee.company_id == auth.company_id, Employee.employment_status == "ACTIVE")) or 0
    present_today = db.scalar(select(func.count(AttendanceLog.id)).where(AttendanceLog.company_id == auth.company_id, AttendanceLog.attendance_date == today, AttendanceLog.status.in_(["PRESENT", "LATE"]))) or 0
    late_today = db.scalar(select(func.count(AttendanceLog.id)).where(AttendanceLog.company_id == auth.company_id, AttendanceLog.attendance_date == today, AttendanceLog.status == "LATE")) or 0
    pending_leaves = db.scalar(select(func.count(LeaveApplication.id)).where(LeaveApplication.company_id == auth.company_id, LeaveApplication.status == "PENDING")) or 0
    latest_run = db.scalar(select(PayrollRun).where(PayrollRun.company_id == auth.company_id).order_by(PayrollRun.id.desc()))
    return success_response(
        {
            "total_employees": total_emp,
            "present_today": present_today,
            "absent_today": max(0, total_emp - present_today),
            "late_arrivals": late_today,
            "pending_leave_approvals": pending_leaves,
            "latest_payroll_status": latest_run.status if latest_run else "NOT_RUN",
        },
        request,
    )
