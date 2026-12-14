"""Idempotent 8-Month Historical + 3-Industry Demo Data Seeder for RSR TECH ERP (MySQL 8.4 LTS).

Populates 8 full months (May 2026 – December 2026) of realistic, balanced, cross-module
business transactions across:
  - Primary Default Company (active on login)
  - Aarav Retail Mart (RETAIL)
  - Nova Precision Manufacturing (MANUFACTURING)
  - BrightPath Professional Services (IT_SERVICES)

Safe to re-run multiple times without creating duplicate records.
Never run against production customer databases.
"""
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from sqlalchemy import select
from app.core.database import PlatformSessionLocal, TenantSessionLocal
from app.core.tenant import TenantContext, reset_tenant_context, set_tenant_context
from app.modules.administration.router import INDUSTRY_TEMPLATES
from app.modules.crm.models import CrmLead, CrmOpportunity, Customer, SupportTicket
from app.modules.finance.models import Account, JournalEntry, JournalEntryLine
from app.modules.hr_payroll.models import AttendanceLog, Employee, LeaveApplication, PayrollRun
from app.modules.inventory.models import Product, StockBalance, StockLedgerEntry, UnitOfMeasurement, Warehouse
from app.modules.manufacturing.models import BillOfMaterial, BomLine, ProductionException, ProductionOrder, WorkCentre
from app.modules.organisation.models import Company, FinancialPeriod, FiscalYear, Organisation
from app.modules.platform_console.models import Tenant
from app.modules.procurement.models import GoodsReceiptNote, PurchaseOrder, Supplier, VendorInvoice
from app.modules.projects.models import Project, ProjectTask, Timesheet
from app.modules.sales.models import CustomerPayment, SalesInvoice, SalesOrder

EIGHT_MONTHS = [
    (2026, 5),
    (2026, 6),
    (2026, 7),
    (2026, 8),
    (2026, 9),
    (2026, 10),
    (2026, 11),
    (2026, 12),
]


def _ensure_fy_and_periods(db, tenant_id: int, company_id: int) -> dict[tuple[int, int], FinancialPeriod]:
    fy = db.scalar(select(FiscalYear).where(FiscalYear.company_id == company_id, FiscalYear.name == "FY 2026-2027"))
    if not fy:
        fy = FiscalYear(
            tenant_id=tenant_id,
            company_id=company_id,
            name="FY 2026-2027",
            start_date=date(2026, 4, 1),
            end_date=date(2027, 3, 31),
            status="OPEN",
        )
        db.add(fy)
        db.flush()

    periods: dict[tuple[int, int], FinancialPeriod] = {}
    for yr, mo in EIGHT_MONTHS:
        p_start = date(yr, mo, 1)
        p_end = date(yr, mo, monthrange(yr, mo)[1])
        fp = db.scalar(
            select(FinancialPeriod).where(
                FinancialPeriod.company_id == company_id,
                FinancialPeriod.start_date <= p_start,
                FinancialPeriod.end_date >= p_start,
            )
        )
        if not fp:
            fp = FinancialPeriod(
                tenant_id=tenant_id,
                company_id=company_id,
                fiscal_year_id=fy.id,
                period_name=f"{yr}-{mo:02d}",
                start_date=p_start,
                end_date=p_end,
                status="OPEN",
            )
            db.add(fp)
            db.flush()
        periods[(yr, mo)] = fp
    return periods


def _ensure_coa(db, tenant_id: int, company_id: int, currency: str) -> dict[str, Account]:
    defaults = [
        ("1000", "Cash & Bank", "ASSET"),
        ("1100", "Accounts Receivable", "ASSET"),
        ("1200", "Inventory Asset", "ASSET"),
        ("2000", "Accounts Payable", "LIABILITY"),
        ("3000", "Owner Equity", "EQUITY"),
        ("4000", "Sales Revenue", "REVENUE"),
        ("5000", "Cost of Goods Sold", "EXPENSE"),
        ("5100", "Payroll & Operating Expense", "EXPENSE"),
    ]
    accs: dict[str, Account] = {}
    for code, name, atype in defaults:
        a = db.scalar(select(Account).where(Account.company_id == company_id, Account.code == code))
        if not a:
            a = Account(
                tenant_id=tenant_id,
                company_id=company_id,
                code=code,
                name=name,
                account_type=atype,
                currency_code=currency,
                is_active=True,
            )
            db.add(a)
            db.flush()
        accs[code] = a
    return accs


def _post_balanced_je(
    db,
    tenant_id: int,
    company_id: int,
    fp_id: int,
    entry_no: str,
    posting_dt: date,
    currency: str,
    debit_acc_id: int,
    credit_acc_id: int,
    amount: Decimal,
    narration: str,
    source_module: str = "FINANCE",
) -> JournalEntry:
    je = db.scalar(select(JournalEntry).where(JournalEntry.company_id == company_id, JournalEntry.entry_number == entry_no))
    if je:
        return je
    je = JournalEntry(
        tenant_id=tenant_id,
        company_id=company_id,
        financial_period_id=fp_id,
        entry_number=entry_no,
        posting_date=posting_dt,
        source_module=source_module,
        currency_code=currency,
        total_debit=amount,
        total_credit=amount,
        status="POSTED",
        narration=narration,
        posted_at=datetime(posting_dt.year, posting_dt.month, posting_dt.day, 12, 0, tzinfo=timezone.utc),
    )
    db.add(je)
    db.flush()
    db.add(
        JournalEntryLine(
            tenant_id=tenant_id,
            company_id=company_id,
            journal_entry_id=je.id,
            account_id=debit_acc_id,
            debit_base=amount,
            credit_base=Decimal("0.0000"),
            debit_txn=amount,
            credit_txn=Decimal("0.0000"),
            line_memo=narration,
        )
    )
    db.add(
        JournalEntryLine(
            tenant_id=tenant_id,
            company_id=company_id,
            journal_entry_id=je.id,
            account_id=credit_acc_id,
            debit_base=Decimal("0.0000"),
            credit_base=amount,
            debit_txn=Decimal("0.0000"),
            credit_txn=amount,
            line_memo=narration,
        )
    )
    return je


def _seed_8_months_for_company(
    db,
    tenant_id: int,
    comp: Company,
    prefix: str,
    revenue_scale: Decimal,
) -> dict:
    cid = comp.id
    curr = comp.base_currency or "INR"
    periods = _ensure_fy_and_periods(db, tenant_id, cid)
    accs = _ensure_coa(db, tenant_id, cid, curr)

    # Warehouse
    wh = db.scalar(select(Warehouse).where(Warehouse.company_id == cid).limit(1))
    if not wh:
        wh = Warehouse(tenant_id=tenant_id, company_id=cid, code=f"WH-{prefix}-MAIN", name=f"{comp.legal_name} Main Store", is_default=True)
        db.add(wh)
        db.flush()

    # Default Unit of Measure
    uom = db.scalar(select(UnitOfMeasurement).where(UnitOfMeasurement.code == "PCS"))
    if not uom:
        uom = UnitOfMeasurement(tenant_id=tenant_id, code="PCS", name="Pieces")
        db.add(uom)
        db.flush()

    # Products (raw material + finished / trade item)
    p_rm = db.scalar(select(Product).where(Product.company_id == cid, Product.sku == f"{prefix}-RM-01"))
    if not p_rm:
        p_rm = Product(
            tenant_id=tenant_id,
            company_id=cid,
            sku=f"{prefix}-RM-01",
            name=f"{comp.legal_name} Core Component",
            product_type="GOODS",
            uom_id=uom.id,
            purchase_cost=Decimal("450.0000"),
            selling_price=Decimal("720.0000"),
            reorder_level=Decimal("25.0000"),
        )
        db.add(p_rm)
        db.flush()

    p_fg = db.scalar(select(Product).where(Product.company_id == cid, Product.sku == f"{prefix}-FG-01"))
    if not p_fg:
        p_fg = Product(
            tenant_id=tenant_id,
            company_id=cid,
            sku=f"{prefix}-FG-01",
            name=f"{comp.legal_name} Flagship Unit",
            product_type="GOODS",
            uom_id=uom.id,
            purchase_cost=Decimal("1800.0000"),
            selling_price=Decimal("3200.0000"),
            reorder_level=Decimal("15.0000"),
        )
        db.add(p_fg)
        db.flush()

    # Stock balances
    for prod, init_qty, unit_c in [(p_rm, Decimal("120.0000"), Decimal("450.0000")), (p_fg, Decimal("45.0000"), Decimal("1800.0000"))]:
        bal = db.scalar(select(StockBalance).where(StockBalance.company_id == cid, StockBalance.warehouse_id == wh.id, StockBalance.product_id == prod.id))
        if not bal:
            db.add(
                StockBalance(
                    tenant_id=tenant_id,
                    company_id=cid,
                    warehouse_id=wh.id,
                    product_id=prod.id,
                    qty_on_hand=init_qty,
                    qty_reserved=Decimal("5.0000"),
                    avg_unit_cost=unit_c,
                )
            )
            db.add(
                StockLedgerEntry(
                    tenant_id=tenant_id,
                    company_id=cid,
                    warehouse_id=wh.id,
                    product_id=prod.id,
                    movement_type="ADJUSTMENT",
                    source_doc_type="DEMO_8M_SEED",
                    source_doc_id=1,
                    qty_change=init_qty,
                    unit_cost=unit_c,
                    value_change=init_qty * unit_c,
                    running_qty=init_qty,
                    posting_time=datetime(2026, 5, 1, 9, 0, tzinfo=timezone.utc),
                )
            )

    # Supplier & Customer
    sup = db.scalar(select(Supplier).where(Supplier.company_id == cid, Supplier.supplier_code == f"SUP-{prefix}-01"))
    if not sup:
        sup = Supplier(tenant_id=tenant_id, company_id=cid, supplier_code=f"SUP-{prefix}-01", company_name=f"{prefix} Global Suppliers Ltd", email=f"supply@{prefix.lower()}.demo")
        db.add(sup)
        db.flush()

    cust = db.scalar(select(Customer).where(Customer.company_id == cid, Customer.customer_code == f"CUST-{prefix}-01"))
    if not cust:
        cust = Customer(tenant_id=tenant_id, company_id=cid, customer_code=f"CUST-{prefix}-01", name=f"{prefix} Key Enterprise Client", customer_type="CORPORATE", email=f"client@{prefix.lower()}.demo", credit_limit=Decimal("500000.0000"))
        db.add(cust)
        db.flush()

    # Employees
    emp = db.scalar(select(Employee).where(Employee.company_id == cid, Employee.employee_code == f"EMP-{prefix}-01"))
    if not emp:
        emp = Employee(
            tenant_id=tenant_id,
            company_id=cid,
            employee_code=f"EMP-{prefix}-01",
            first_name="Aarav",
            last_name="Mehta",
            email=f"aarav.{prefix.lower()}@rsrtech.demo",
            designation="Operations Manager",
            date_of_joining=date(2025, 4, 1),
            base_salary=Decimal("65000.0000"),
            allowances=Decimal("12000.0000"),
            tax_deduction_pct=Decimal("10.0000"),
        )
        db.add(emp)
        db.flush()

    # Manufacturing Work Centre & BOM
    wc = db.scalar(select(WorkCentre).where(WorkCentre.company_id == cid, WorkCentre.code == f"WC-{prefix}-01"))
    if not wc:
        wc = WorkCentre(tenant_id=tenant_id, company_id=cid, code=f"WC-{prefix}-01", name="Primary Assembly Line", hourly_cost_rate=Decimal("950.0000"), capacity_per_day=Decimal("16.00"))
        db.add(wc)
        db.flush()

    bom = db.scalar(select(BillOfMaterial).where(BillOfMaterial.company_id == cid, BillOfMaterial.bom_code == f"BOM-{prefix}-01"))
    if not bom:
        bom = BillOfMaterial(tenant_id=tenant_id, company_id=cid, bom_code=f"BOM-{prefix}-01", finished_product_id=p_fg.id, output_qty=Decimal("1.0000"))
        db.add(bom)
        db.flush()
        db.add(BomLine(tenant_id=tenant_id, bom_id=bom.id, component_product_id=p_rm.id, qty_required=Decimal("3.0000"), scrap_pct=Decimal("2.00")))

    # Project
    proj = db.scalar(select(Project).where(Project.company_id == cid, Project.project_code == f"PRJ-{prefix}-2026"))
    if not proj:
        proj = Project(
            tenant_id=tenant_id,
            company_id=cid,
            project_code=f"PRJ-{prefix}-2026",
            name=f"{comp.legal_name} 2026 Expansion Program",
            customer_id=cust.id,
            budget_amount=Decimal("850000.0000"),
            billed_amount=Decimal("520000.0000"),
            start_date=date(2026, 5, 1),
            end_date=date(2026, 12, 31),
            health_status="ON_TRACK",
            status="ACTIVE",
        )
        db.add(proj)
        db.flush()

    # Loop through all 8 months (May 2026 – Dec 2026)
    lead_statuses = ["CONVERTED", "CONVERTED", "QUALIFIED", "QUALIFIED", "CONTACTED", "CONTACTED", "NEW", "NEW"]
    for idx, (yr, mo) in enumerate(EIGHT_MONTHS):
        ym = f"{yr}-{mo:02d}"
        m_date = date(yr, mo, 12)
        fp = periods[(yr, mo)]
        growth = Decimal(str(1.0 + idx * 0.12))

        # 1. Sales Order -> Invoice -> Payment + Balanced Revenue & Cash Journals
        so_no = f"SO-{prefix}-{yr}{mo:02d}"
        so = db.scalar(select(SalesOrder).where(SalesOrder.company_id == cid, SalesOrder.order_number == so_no))
        qty_so = Decimal(str(8 + idx * 2))
        unit_p = (Decimal("3200.0000") * revenue_scale).quantize(Decimal("0.01"))
        sub_so = (qty_so * unit_p * growth).quantize(Decimal("0.01"))
        tax_so = (sub_so * Decimal("0.18")).quantize(Decimal("0.01"))
        grand_so = sub_so + tax_so
        is_latest = idx == len(EIGHT_MONTHS) - 1

        if not so:
            so = SalesOrder(
                tenant_id=tenant_id,
                company_id=cid,
                order_number=so_no,
                customer_id=cust.id,
                warehouse_id=wh.id,
                product_id=p_fg.id,
                order_date=m_date,
                currency_code=curr,
                qty_ordered=qty_so,
                qty_delivered=qty_so if not is_latest else Decimal("0.0000"),
                unit_price=unit_p,
                tax_rate_pct=Decimal("18.0000"),
                subtotal=sub_so,
                tax_total=tax_so,
                grand_total=grand_so,
                status="CONFIRMED" if is_latest else "INVOICED",
            )
            db.add(so)
            db.flush()

        inv_no = f"INV-{prefix}-{yr}{mo:02d}"
        inv = db.scalar(select(SalesInvoice).where(SalesInvoice.company_id == cid, SalesInvoice.invoice_number == inv_no))
        if not inv:
            je_rev = _post_balanced_je(
                db, tenant_id, cid, fp.id, f"JE-REV-{prefix}-{yr}{mo:02d}", m_date, curr,
                accs["1100"].id, accs["4000"].id, grand_so, f"Monthly sales invoice {inv_no} ({ym})", "SALES",
            )
            inv = SalesInvoice(
                tenant_id=tenant_id,
                company_id=cid,
                invoice_number=inv_no,
                customer_id=cust.id,
                sales_order_id=so.id,
                invoice_date=m_date,
                due_date=m_date + timedelta(days=30),
                subtotal=sub_so,
                tax_total=tax_so,
                grand_total=grand_so,
                paid_amount=Decimal("0.0000") if is_latest else grand_so,
                status="POSTED" if is_latest else "PAID",
                journal_entry_id=je_rev.id,
            )
            db.add(inv)
            db.flush()

            if not is_latest:
                je_cash = _post_balanced_je(
                    db, tenant_id, cid, fp.id, f"JE-RCPT-{prefix}-{yr}{mo:02d}", m_date + timedelta(days=5), curr,
                    accs["1000"].id, accs["1100"].id, grand_so, f"Customer receipt for {inv_no}", "SALES",
                )
                db.add(
                    CustomerPayment(
                        tenant_id=tenant_id,
                        company_id=cid,
                        payment_number=f"RCPT-{prefix}-{yr}{mo:02d}",
                        customer_id=cust.id,
                        sales_invoice_id=inv.id,
                        payment_date=m_date + timedelta(days=5),
                        amount=grand_so,
                        payment_method="BANK_TRANSFER",
                        journal_entry_id=je_cash.id,
                    )
                )

        # 2. Purchase Order -> GRN -> Vendor Bill + COGS/Expense Journal
        po_no = f"PO-{prefix}-{yr}{mo:02d}"
        po = db.scalar(select(PurchaseOrder).where(PurchaseOrder.company_id == cid, PurchaseOrder.po_number == po_no))
        qty_po = Decimal(str(20 + idx * 3))
        unit_c = (Decimal("450.0000") * revenue_scale).quantize(Decimal("0.01"))
        po_total = (qty_po * unit_c).quantize(Decimal("0.01"))
        if not po:
            po = PurchaseOrder(
                tenant_id=tenant_id,
                company_id=cid,
                po_number=po_no,
                supplier_id=sup.id,
                order_date=m_date - timedelta(days=4),
                expected_date=m_date,
                product_id=p_rm.id,
                qty_ordered=qty_po,
                qty_received=qty_po if not is_latest else Decimal("0.0000"),
                unit_price=unit_c,
                grand_total=po_total,
                status="APPROVED" if is_latest else "RECEIVED",
            )
            db.add(po)
            db.flush()

            if not is_latest:
                grn = GoodsReceiptNote(
                    tenant_id=tenant_id,
                    company_id=cid,
                    grn_number=f"GRN-{prefix}-{yr}{mo:02d}",
                    purchase_order_id=po.id,
                    warehouse_id=wh.id,
                    received_date=m_date,
                    qty_received=qty_po,
                    qc_status="PASSED",
                    status="POSTED",
                )
                db.add(grn)
                db.flush()
                je_ap = _post_balanced_je(
                    db, tenant_id, cid, fp.id, f"JE-AP-{prefix}-{yr}{mo:02d}", m_date, curr,
                    accs["5000"].id, accs["2000"].id, po_total, f"Supplier bill for {po_no} ({ym})", "PROCUREMENT",
                )
                db.add(
                    VendorInvoice(
                        tenant_id=tenant_id,
                        company_id=cid,
                        bill_number=f"BILL-{prefix}-{yr}{mo:02d}",
                        supplier_id=sup.id,
                        purchase_order_id=po.id,
                        grn_id=grn.id,
                        bill_date=m_date,
                        due_date=m_date + timedelta(days=30),
                        billed_qty=qty_po,
                        billed_unit_price=unit_c,
                        grand_total=po_total,
                        paid_amount=po_total,
                        three_way_match="MATCHED",
                        status="PAID",
                        journal_entry_id=je_ap.id,
                    )
                )

        # 3. Monthly Payroll Run + Attendance + Operating Expense Journal
        if not db.scalar(select(PayrollRun).where(PayrollRun.company_id == cid, PayrollRun.payroll_month == ym)):
            gross = Decimal("77000.0000")
            ded = Decimal("7700.0000")
            net = gross - ded
            je_pay = _post_balanced_je(
                db, tenant_id, cid, fp.id, f"JE-PAY-{prefix}-{yr}{mo:02d}", date(yr, mo, 28 if mo != 12 else 14), curr,
                accs["5100"].id, accs["1000"].id, net, f"Demo Payroll Run {ym}", "HR_PAYROLL",
            )
            db.add(
                PayrollRun(
                    tenant_id=tenant_id,
                    company_id=cid,
                    payroll_month=ym,
                    total_gross=gross,
                    total_deductions=ded,
                    total_net=net,
                    status="POSTED" if not is_latest else "APPROVED",
                    journal_entry_id=je_pay.id,
                )
            )

        att_dt = date(yr, mo, 10)
        if not db.scalar(select(AttendanceLog).where(AttendanceLog.company_id == cid, AttendanceLog.employee_id == emp.id, AttendanceLog.attendance_date == att_dt)):
            db.add(AttendanceLog(tenant_id=tenant_id, company_id=cid, employee_id=emp.id, attendance_date=att_dt, work_mode="OFFICE", status="PRESENT", overtime_mins=30 if idx % 2 == 0 else 0))

        # 4. CRM Lead & Opportunity per month
        l_code = f"LD-{prefix}-{yr}{mo:02d}"
        if not db.scalar(select(CrmLead).where(CrmLead.company_id == cid, CrmLead.lead_code == l_code)):
            db.add(
                CrmLead(
                    tenant_id=tenant_id,
                    company_id=cid,
                    lead_code=l_code,
                    full_name=f"Prospect {idx + 1} ({ym})",
                    company_name=f"Horizon Corp {mo:02d}",
                    email=f"lead{mo:02d}@{prefix.lower()}.demo",
                    source="WEBSITE" if idx % 2 == 0 else "REFERRAL",
                    score=65 + idx * 4,
                    status=lead_statuses[idx],
                )
            )
            db.add(
                CrmOpportunity(
                    tenant_id=tenant_id,
                    company_id=cid,
                    customer_id=cust.id,
                    title=f"Q{(mo - 1)//3 + 1} Expansion Deal ({ym})",
                    stage="WON" if idx < 5 else "PROPOSAL",
                    expected_value=(Decimal("95000.0000") * growth).quantize(Decimal("0.01")),
                    probability_pct=Decimal("100.00") if idx < 5 else Decimal("65.00"),
                    expected_close=m_date + timedelta(days=15),
                    status="WON" if idx < 5 else "OPEN",
                )
            )

        # 5. Monthly Production Order
        mo_no = f"MO-{prefix}-{yr}{mo:02d}"
        if not db.scalar(select(ProductionOrder).where(ProductionOrder.company_id == cid, ProductionOrder.order_number == mo_no)):
            mo_status = "COMPLETED" if idx < 6 else ("IN_PROGRESS" if idx == 6 else "PLANNED")
            p_qty = Decimal(str(10 + idx * 2))
            db.add(
                ProductionOrder(
                    tenant_id=tenant_id,
                    company_id=cid,
                    order_number=mo_no,
                    bom_id=bom.id,
                    warehouse_id=wh.id,
                    planned_qty=p_qty,
                    produced_qty=p_qty if mo_status == "COMPLETED" else Decimal("0.0000"),
                    scrap_qty=Decimal("1.0000") if mo_status == "COMPLETED" else Decimal("0.0000"),
                    planned_start=m_date - timedelta(days=5),
                    planned_end=m_date + timedelta(days=5),
                    status=mo_status,
                )
            )

        # 6. Project Task & Monthly Timesheet
        t_title = f"Milestone {idx + 1} Delivery ({ym})"
        if not db.scalar(select(ProjectTask).where(ProjectTask.project_id == proj.id, ProjectTask.title == t_title)):
            tk = ProjectTask(
                tenant_id=tenant_id,
                project_id=proj.id,
                title=t_title,
                due_date=m_date + timedelta(days=10),
                estimated_hours=Decimal("40.00"),
                status="DONE" if idx < 6 else "IN_PROGRESS",
            )
            db.add(tk)
            db.flush()
            db.add(
                Timesheet(
                    tenant_id=tenant_id,
                    company_id=cid,
                    project_id=proj.id,
                    task_id=tk.id,
                    employee_id=emp.id,
                    work_date=m_date,
                    hours_logged=Decimal("36.00"),
                    hourly_cost_rate=Decimal("1200.0000"),
                    is_billable=True,
                    status="APPROVED",
                )
            )

    # One pending leave & one support ticket & one manufacturing alert for Action Center demo
    if not db.scalar(select(LeaveApplication).where(LeaveApplication.company_id == cid, LeaveApplication.employee_id == emp.id)):
        db.add(LeaveApplication(tenant_id=tenant_id, company_id=cid, employee_id=emp.id, leave_type_code="CASUAL", start_date=date(2026, 12, 22), end_date=date(2026, 12, 23), total_days=Decimal("2.00"), status="PENDING"))
    if not db.scalar(select(SupportTicket).where(SupportTicket.company_id == cid, SupportTicket.ticket_number == f"TKT-{prefix}-001")):
        db.add(SupportTicket(tenant_id=tenant_id, company_id=cid, ticket_number=f"TKT-{prefix}-001", customer_id=cust.id, subject="Invoice GST breakdown clarification", priority="HIGH", status="OPEN"))
    if not db.scalar(select(ProductionException).where(ProductionException.company_id == cid, ProductionException.title == f"Raw Material Check — {prefix}")):
        db.add(ProductionException(tenant_id=tenant_id, company_id=cid, severity="HIGH", category="MATERIAL_SHORTAGE", title=f"Raw Material Check — {prefix}", status="OPEN"))

    return {"company_code": comp.code, "months_seeded": 8}


def seed_demo_industries(tenant_slug: str = "rsr-demo") -> dict:
    with PlatformSessionLocal() as pdb:
        tenant = pdb.scalar(select(Tenant).where(Tenant.slug == tenant_slug))
        if not tenant:
            tenant = pdb.scalar(select(Tenant).limit(1))
        if not tenant:
            raise RuntimeError("No tenant found. Run `python -m app.cli.seed` first.")
        tenant_id = tenant.id
        iso_mode = tenant.isolation_mode

    tok = set_tenant_context(TenantContext(tenant_id=tenant_id, company_id=None, isolation_mode=iso_mode))
    try:
        with TenantSessionLocal() as db:
            org = db.scalar(select(Organisation).limit(1))
            if not org:
                org = Organisation(tenant_id=tenant_id, code="RSR-DEMO-ORG", name="RSR Demo Group")
                db.add(org)
                db.flush()

            seeded = []
            # 1. Seed 8 months into existing default company so login immediately shows rich 8-month data
            default_comp = db.scalar(select(Company).order_by(Company.id.asc()).limit(1))
            if default_comp:
                seeded.append(_seed_8_months_for_company(db, tenant_id, default_comp, "HQ", Decimal("1.25")))

            # 2. Seed 3 Industry Demo Companies (each with 8 months of live data!)
            for code, legal_name, tpl_code, prefix, scale in [
                ("RET-AARAV", "Aarav Retail Mart", "RETAIL", "RET", Decimal("1.00")),
                ("MFG-NOVA", "Nova Precision Manufacturing", "MANUFACTURING", "MFG", Decimal("1.80")),
                ("SRV-BRIGHT", "BrightPath Professional Services", "IT_SERVICES", "SRV", Decimal("1.40")),
            ]:
                comp = db.scalar(select(Company).where(Company.code == code))
                if not comp:
                    comp = Company(
                        tenant_id=tenant_id,
                        organisation_id=org.id,
                        code=code,
                        legal_name=legal_name,
                        trade_name=legal_name,
                        base_currency="INR",
                        timezone="Asia/Kolkata",
                        settings_json={"industry_template": tpl_code, "industry_config": INDUSTRY_TEMPLATES[tpl_code], "is_demo": True},
                    )
                    db.add(comp)
                    db.flush()
                seeded.append(_seed_8_months_for_company(db, tenant_id, comp, prefix, scale))

            db.commit()
            return {"tenant_id": tenant_id, "seeded_companies": seeded, "range": "2026-05 to 2026-12 (8 months)"}
    finally:
        reset_tenant_context(tok)


if __name__ == "__main__":
    print(seed_demo_industries())
