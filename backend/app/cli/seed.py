"""Idempotent seed script for RSR TECH ERP (MySQL 8.4 LTS)."""
import uuid
from datetime import date, timedelta
from decimal import Decimal
from sqlalchemy import select
from app.core.database import PlatformBase, PlatformSessionLocal, TenantBase, TenantSessionLocal, platform_engine, tenant_shared_engine, utcnow
from app.core.security import hash_password
from app.core.tenant import TenantContext, reset_tenant_context, set_tenant_context
from app.modules.administration.models import Permission, Role, RolePermission, User, UserRole
from app.modules.crm import models as _crm_models  # noqa: F401
from app.modules.finance import models as _fin_models  # noqa: F401
from app.modules.hr_payroll import models as _hr_models  # noqa: F401
from app.modules.inventory import models as _inv_models  # noqa: F401
from app.modules.manufacturing import models as _mfg_models  # noqa: F401
from app.modules.organisation.models import Branch, Company, Department, FinancialPeriod, FiscalYear, Organisation
from app.modules.platform_console.models import Currency, PlatformUser, SubscriptionPlan, Tenant, TenantSubscription
from app.modules.procurement import models as _proc_models  # noqa: F401
from app.modules.projects import models as _proj_models  # noqa: F401
from app.modules.sales import models as _sales_models  # noqa: F401

CORE_PERMISSIONS = [
    ("*", "system", "Full Tenant Super Administrator access"),
    ("org:organisation:read", "organisation", "Read organisations"),
    ("org:organisation:write", "organisation", "Create/update organisations"),
    ("org:company:read", "organisation", "Read companies"),
    ("org:company:write", "organisation", "Create/update companies"),
    ("org:branch:read", "organisation", "Read branches & business units"),
    ("org:branch:write", "organisation", "Create/update branches & business units"),
    ("org:department:read", "organisation", "Read departments"),
    ("org:department:write", "organisation", "Create/update departments"),
    ("org:fiscal:read", "organisation", "Read fiscal years & financial periods"),
    ("org:fiscal:write", "organisation", "Manage fiscal years & close periods"),
    ("admin:user:read", "administration", "Read tenant users"),
    ("admin:user:write", "administration", "Create/update tenant users"),
    ("admin:role:read", "administration", "Read roles & permissions"),
    ("admin:role:write", "administration", "Manage roles & user role assignments"),
    ("admin:audit:read", "administration", "Read immutable audit logs"),
    ("finance:account:read", "finance", "Read Chart of Accounts, Cost Centres, Banks, Fixed Assets"),
    ("finance:account:write", "finance", "Manage Chart of Accounts, Cost Centres, Banks, Fixed Assets, Budgets"),
    ("finance:journal:read", "finance", "Read Journal Entries & General Ledger"),
    ("finance:journal:write", "finance", "Create & delete draft Journal Entries"),
    ("finance:journal:post", "finance", "Post & reverse Journal Entries and run Depreciation"),
    ("finance:report:read", "finance", "Read Trial Balance, P&L, Balance Sheet & Finance Dashboard"),
    ("inventory:product:read", "inventory", "Read products, UOMs & categories"),
    ("inventory:product:write", "inventory", "Manage products, UOMs & categories"),
    ("inventory:warehouse:read", "inventory", "Read warehouses"),
    ("inventory:warehouse:write", "inventory", "Manage warehouses"),
    ("inventory:stock:read", "inventory", "Read stock balances, ledger & inventory dashboard"),
    ("inventory:stock:write", "inventory", "Record stock adjustments & transfers"),
    ("procurement:supplier:read", "procurement", "Read supplier directory"),
    ("procurement:supplier:write", "procurement", "Manage suppliers"),
    ("procurement:po:read", "procurement", "Read purchase orders & procurement dashboard"),
    ("procurement:po:write", "procurement", "Create/edit purchase orders"),
    ("procurement:po:approve", "procurement", "Approve purchase orders"),
    ("procurement:grn:read", "procurement", "Read goods receipt notes"),
    ("procurement:grn:write", "procurement", "Create & post goods receipt notes"),
    ("procurement:bill:read", "procurement", "Read vendor invoices"),
    ("procurement:bill:write", "procurement", "Create & post vendor invoices"),
    ("crm:lead:read", "crm", "Read CRM leads & CRM dashboard"),
    ("crm:lead:write", "crm", "Create & convert CRM leads"),
    ("crm:customer:read", "crm", "Read customers"),
    ("crm:customer:write", "crm", "Manage customers"),
    ("crm:opportunity:read", "crm", "Read opportunities"),
    ("crm:opportunity:write", "crm", "Manage opportunities"),
    ("crm:ticket:read", "crm", "Read support tickets"),
    ("crm:ticket:write", "crm", "Manage support tickets"),
    ("sales:order:read", "sales", "Read sales orders & sales dashboard"),
    ("sales:order:write", "sales", "Create & deliver sales orders"),
    ("sales:order:approve", "sales", "Confirm & approve sales orders"),
    ("sales:invoice:read", "sales", "Read sales invoices"),
    ("sales:invoice:write", "sales", "Create, post invoices & record receipts"),
    ("hr:employee:read", "hr_payroll", "Read employees & HR dashboard"),
    ("hr:employee:write", "hr_payroll", "Register & manage employees"),
    ("hr:attendance:read", "hr_payroll", "Read attendance logs"),
    ("hr:attendance:write", "hr_payroll", "Clock in/out & record attendance"),
    ("hr:leave:read", "hr_payroll", "Read leave applications"),
    ("hr:leave:write", "hr_payroll", "Apply for leave"),
    ("hr:leave:approve", "hr_payroll", "Approve/reject leave applications"),
    ("hr:payroll:read", "hr_payroll", "Read payroll runs & payslips"),
    ("hr:payroll:write", "hr_payroll", "Prepare payroll runs"),
    ("hr:payroll:approve", "hr_payroll", "Approve & post payroll runs to GL"),
    ("mfg:order:read", "manufacturing", "Read work centres, BOMs, production orders & Action Center"),
    ("mfg:order:write", "manufacturing", "Manage work centres, BOMs, production orders & exceptions"),
    ("projects:project:read", "projects", "Read projects, tasks, timesheets & executive project dashboard"),
    ("projects:project:write", "projects", "Manage projects, tasks, timesheets & defects"),
    ("admin:approval:read", "administration", "Read approval policies & requests"),
    ("admin:approval:write", "administration", "Manage approval policies & decide requests"),
    ("admin:integration:read", "administration", "Read integration configuration status"),
    ("admin:integration:write", "administration", "Configure encrypted third-party integrations"),
    ("reports:executive:read", "reporting", "Access Global Executive Dashboard & CSV/Excel exports"),
]


def seed_all() -> None:
    PlatformBase.metadata.create_all(bind=platform_engine)
    TenantBase.metadata.create_all(bind=tenant_shared_engine)

    with PlatformSessionLocal() as pdb:
        for code, name, sym in [("USD", "US Dollar", "$"), ("INR", "Indian Rupee", "₹"), ("EUR", "Euro", "€"), ("GBP", "British Pound", "£")]:
            if not pdb.get(Currency, code):
                pdb.add(Currency(code=code, name=name, symbol=sym, decimal_places=2))
        pdb.flush()

        plan = pdb.scalar(select(SubscriptionPlan).where(SubscriptionPlan.code == "ENTERPRISE_GLOBAL"))
        if not plan:
            plan = SubscriptionPlan(
                code="ENTERPRISE_GLOBAL",
                name="Enterprise Global Suite",
                billing_cycle="MONTHLY",
                base_price=Decimal("499.0000"),
                currency_code="USD",
                max_users=250,
                max_companies=25,
                max_storage_gb=500,
                included_modules=["M01", "M02", "M03", "M04", "M05", "M06", "M07", "M08", "M09", "M10", "M11"],
            )
            pdb.add(plan)
            pdb.flush()

        if not pdb.scalar(select(PlatformUser).where(PlatformUser.email == "superadmin@rsrtech.com")):
            pdb.add(
                PlatformUser(
                    email="superadmin@rsrtech.com",
                    full_name="RSR Platform Super Admin",
                    password_hash=hash_password("PlatformAdmin#2026"),
                    role="SUPER_ADMIN",
                )
            )

        tenant = pdb.scalar(select(Tenant).where(Tenant.slug == "rsr-global"))
        if not tenant:
            tenant = Tenant(
                public_id=str(uuid.uuid4()),
                slug="rsr-global",
                name="RSR Global Industries",
                industry_type="MANUFACTURING",
                status="ACTIVE",
                isolation_mode="SHARED_DB",
                primary_email="admin@rsrglobal.com",
                country_code="US",
                default_currency="USD",
            )
            pdb.add(tenant)
            pdb.flush()
            pdb.add(
                TenantSubscription(
                    tenant_id=tenant.id,
                    plan_id=plan.id,
                    status="ACTIVE",
                    starts_at=utcnow(),
                    ends_at=utcnow() + timedelta(days=365),
                )
            )
        pdb.commit()
        tenant_id = tenant.id

    tok = set_tenant_context(TenantContext(tenant_id=tenant_id))
    try:
        with TenantSessionLocal() as tdb:
            perm_map = {}
            for code, mod, desc in CORE_PERMISSIONS:
                p = tdb.scalar(select(Permission).where(Permission.code == code))
                if not p:
                    p = Permission(code=code, module_name=mod, description=desc)
                    tdb.add(p)
                    tdb.flush()
                perm_map[code] = p

            org = tdb.scalar(select(Organisation).where(Organisation.code == "RSR-HOLDING"))
            if not org:
                org = Organisation(tenant_id=tenant_id, code="RSR-HOLDING", name="RSR Global Holdings")
                tdb.add(org)
                tdb.flush()

            comp_us = tdb.scalar(select(Company).where(Company.code == "RSR-US"))
            if not comp_us:
                comp_us = Company(
                    tenant_id=tenant_id,
                    organisation_id=org.id,
                    code="RSR-US",
                    legal_name="RSR Manufacturing USA Inc.",
                    trade_name="RSR USA",
                    base_currency="USD",
                    timezone="America/New_York",
                )
                tdb.add(comp_us)
                tdb.flush()
                tdb.add(Branch(tenant_id=tenant_id, company_id=comp_us.id, code="HQ-NY", name="New York Headquarters", is_headquarters=True))
                tdb.add(Department(tenant_id=tenant_id, company_id=comp_us.id, code="FIN", name="Finance & Accounting"))
                tdb.add(Department(tenant_id=tenant_id, company_id=comp_us.id, code="OPS", name="Manufacturing Operations"))
                fy = FiscalYear(tenant_id=tenant_id, company_id=comp_us.id, name="FY 2026", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31))
                tdb.add(fy)
                tdb.flush()
                tdb.add(FinancialPeriod(tenant_id=tenant_id, company_id=comp_us.id, fiscal_year_id=fy.id, period_name="FY26-Q4", start_date=date(2026, 10, 1), end_date=date(2026, 12, 31)))

            comp_in = tdb.scalar(select(Company).where(Company.code == "RSR-IN"))
            if not comp_in:
                comp_in = Company(
                    tenant_id=tenant_id,
                    organisation_id=org.id,
                    code="RSR-IN",
                    legal_name="RSR Tech India Pvt. Ltd.",
                    trade_name="RSR India",
                    base_currency="INR",
                    timezone="Asia/Kolkata",
                )
                tdb.add(comp_in)
                tdb.flush()
                tdb.add(Branch(tenant_id=tenant_id, company_id=comp_in.id, code="BLR-HQ", name="Bengaluru Tech Hub", is_headquarters=True))

            role = tdb.scalar(select(Role).where(Role.code == "TENANT_ADMIN"))
            if not role:
                role = Role(tenant_id=tenant_id, code="TENANT_ADMIN", name="Tenant Administrator", is_system=True)
                tdb.add(role)
                tdb.flush()
                tdb.add(RolePermission(role_id=role.id, permission_id=perm_map["*"].id))

            admin_user = tdb.scalar(select(User).where(User.email == "admin@rsrglobal.com"))
            if not admin_user:
                admin_user = User(
                    tenant_id=tenant_id,
                    email="admin@rsrglobal.com",
                    full_name="Anil Enterprise Admin",
                    password_hash=hash_password("TenantAdmin#2026"),
                    default_company_id=comp_us.id,
                    email_verified_at=utcnow(),
                )
                tdb.add(admin_user)
                tdb.flush()
                tdb.add(UserRole(tenant_id=tenant_id, user_id=admin_user.id, role_id=role.id, scope_type="TENANT"))

            tdb.commit()
    finally:
        reset_tenant_context(tok)


if __name__ == "__main__":
    seed_all()
    print("RSR TECH ERP MySQL 8.4 seed complete.")
