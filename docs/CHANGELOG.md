# Changelog

All notable changes to **RSR TECH ERP** are documented in this file following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and Semantic Versioning.

## [1.0.0-rc1] - 2026-12-14
### Added
- **Month 10 — Mobile Application (`mobile/`):** React Native TypeScript Android & iOS companion app (`App.tsx`, `src/api/client.ts`) supporting Tenant Login/MFA, Executive KPIs, ESS Attendance, 1-tap Approval Decisions, and Field CRM Leads.
- **Months 11–12 — Production Infrastructure, CI/CD & DR (`infra/`, `.github/workflows/ci.yml`):**
  - Multi-stage non-root `backend/Dockerfile` and `frontend/Dockerfile`.
  - Nginx reverse proxy (`infra/nginx/rsr-erp.conf`) with CSP/HSTS/X-Frame-Options and tiered auth/API rate limiting.
  - Production stack (`infra/docker-compose.prod.yml`) with MySQL 8.4 LTS and Redis 7.
  - GitHub Actions CI pipeline running full MySQL 8.4 LTS integration, Cross-Tenant Isolation, and Workflows A–F QA suite + Frontend production build.
  - Automated MySQL 8.4 consistent backup (`backup_mysql84.ps1`) and restore (`restore_mysql84.ps1`) scripts.

## [0.9.0-month8-9] - 2026-12-14
### Added
- **M10 Enterprise Extensions (`backend/app/modules/administration/`):**
  - Configurable `ApprovalPolicy` & `ApprovalRequest` engine with audited `APPROVED`/`REJECTED` transitions.
  - Encrypted `IntegrationConfig` vault (AES-256/Fernet at rest; secrets never exposed in API responses) supporting SMTP, WhatsApp, SMS, Payment Gateways, GST/E-Invoice, Meta Lead Ads, Telephony, and Webhooks.
- **M11 Business Intelligence & Global Executive Reporting (`backend/app/modules/reporting/` & `frontend/src/pages/ExecutiveDashboardPage.tsx`):**
  - Real-DB `/api/v1/reports/executive-dashboard` aggregating all 14+ PART 6 KPIs across Finance, Sales, Procurement, Inventory, Manufacturing, CRM, HR, Projects, and Approvals (non-AI deterministic Release 1 reporting).
  - Streaming CSV export (`/api/v1/reports/export/executive-summary.csv`).
  - Activated Executive Dashboard as default landing workspace (`/app/dashboard`) with drill-down links to every live ERP module.

## [0.7.0-month7] - 2026-12-14
### Added
- **M07 Manufacturing & Production (`backend/app/modules/manufacturing/` & `frontend/src/pages/ManufacturingPage.tsx`):**
  - MySQL 8.4 LTS models (`WorkCentre`, `BillOfMaterial`, `BomLine`, `ProductionOrder`, `ProductionException`).
  - `ManufacturingService` implementing **Workflow D**: MRP component explosion with scrap allowance, automatic `MATERIAL_BLOCKED` + Action Center exception generation on shortages, shop-floor consumption (`PROD_CONSUME`), finished goods receipt (`PROD_RECEIPT`), yield %, and Production Dashboard.
- **M08 Project Management (`backend/app/modules/projects/` & `frontend/src/pages/ProjectsPage.tsx`):**
  - MySQL 8.4 LTS models (`Project`, `ProjectTask`, `Timesheet`, `ProjectDefect`), project profitability & budget burn calculator, and Executive Project Dashboard (**Workflow F**).
  - Unit (`test_mfg_projects_unit.py`) and MySQL 8.4 Workflow D/F (`test_mfg_projects_mysql.py`) suites.

## [0.6.0-month6] - 2026-12-14
### Added
- **M02 HR & Payroll (`backend/app/modules/hr_payroll/` & `frontend/src/pages/HrPayrollPage.tsx`):**
  - MySQL 8.4 LTS models (`Employee`, `AttendanceLog`, `LeaveApplication`, `PayrollRun`, `Payslip`).
  - `HrPayrollService` implementing **Workflow E (Hire-to-Pay)**: exact `DECIMAL(18,4)` payslip computation (base + allowances + 1.5x overtime - unpaid LOP - tax) and automatic double-entry GL posting (`Dr Salary Expense 5100 / Cr Tax Payable 2200 & Payroll Payable 2300`).
  - Live HR Dashboard KPIs (total employees, present/absent today, late arrivals, pending leave approvals, payroll status) + unit (`test_hr_payroll_unit.py`) and MySQL 8.4 Workflow E (`test_hr_payroll_mysql.py`) test suites.

## [0.5.0-month5] - 2026-12-14
### Added
- **M09 Complete CRM (`backend/app/modules/crm/` & `frontend/src/pages/CrmPage.tsx`):**
  - MySQL 8.4 LTS models (`Customer`, `CrmLead`, `CrmOpportunity`, `SupportTicket`), atomic Lead-to-Customer + Opportunity conversion, pipeline & weighted forecast dashboard KPIs.
- **M05 Sales Management (`backend/app/modules/sales/` & `frontend/src/pages/SalesPage.tsx`):**
  - MySQL 8.4 LTS models (`SalesOrder`, `DeliveryNote`, `SalesInvoice`, `CustomerPayment`) and `SalesOrderToCashService` completing **Workflow A (Lead to Revenue)**: credit-limit validation, stock reservation, delivery with COGS/Inventory GL, invoicing with AR/Revenue/Tax GL, and payment receipt with Bank/AR settlement GL.
  - Unit (`test_sales_crm_unit.py`) and Workflow A MySQL 8.4 (`test_sales_crm_mysql.py`) suites.

## [0.4.0-month4] - 2026-12-14
### Added
- **M04 Inventory & Warehouse (`backend/app/modules/inventory/` & `frontend/src/pages/InventoryPage.tsx`):**
  - MySQL 8.4 LTS models (`UnitOfMeasurement`, `ProductCategory`, `Product`, `ProductVariant`, `Warehouse`, `StockBatch`, `StockBalance`, `StockLedgerEntry`, `StockReservation`, `StockTransfer`).
  - Atomic `InventoryLedgerService` with `SELECT ... FOR UPDATE` row locking, company negative-stock policy guard (`INSUFFICIENT_STOCK`), weighted-average valuation, reservations, and Workflow C inter-warehouse dispatch/receive.
- **M06 Procurement & Purchase (`backend/app/modules/procurement/` & `frontend/src/pages/ProcurementPage.tsx`):**
  - MySQL 8.4 LTS models (`Supplier`, `PurchaseOrder`, `GoodsReceiptNote`, `VendorInvoice`) and `ProcurementService` implementing Workflow B: PO -> Approve -> GRN (Inventory Receipt + GRNI Accrual GL) -> Three-Way Matching (`PO -> GRN -> Bill` with 1% price tolerance & exception blocking) -> Vendor Bill AP GL posting.
  - Unit (`test_inventory_procurement_unit.py`) and MySQL 8.4 Workflow B/C (`test_inventory_procurement_mysql.py`) suites.

## [0.3.0-month3] - 2026-12-14
### Added
- **M03 Finance & Accounting Backend (`backend/app/modules/finance/`):**
  - MySQL 8.4 LTS InnoDB models (`Account`, `CostCentre`, `JournalEntry`, `JournalEntryLine`, `BankAccount`, `FixedAsset`, `Budget`) with `DECIMAL(18,4)` precision and DB-level balanced-journal `CHECK` constraints.
  - Central `FinancePostingService` enforcing exact double-entry balancing, open financial period validation, idempotency deduplication, posted journal immutability (`409 JOURNAL_IMMUTABLE`), controlled linked reversals, monthly depreciation posting, and real-DB Trial Balance, Profit & Loss, and Balance Sheet engines.
  - Standard Enterprise Chart of Accounts seeder (`/api/v1/finance/accounts/seed-standard-coa`) and Finance RBAC permissions.
  - Unit (`test_finance_unit.py`) and MySQL 8.4 integration (`test_finance_mysql.py`) suites.
- **M03 Finance & Accounting Frontend (`frontend/src/pages/FinancePage.tsx`):**
  - Activated Finance & Accounting in the main sidebar and router with live GL KPIs, Equilibrium badge, Chart of Accounts manager, Double-Entry Journal Voucher poster & reverser, Live Trial Balance, and Fixed Assets register.

## [0.2.0-month2] - 2026-12-14
### Added
- **Infrastructure (`infra/`):** Docker Compose stack for **MySQL 8.4 LTS** (InnoDB, utf8mb4, binlog ROW) and **Redis 7**, database init script (`rsr_platform_db`, `rsr_erp_shared`, test schemas), and `.env.example`.
- **Backend (`backend/`):** FastAPI modular monolith with 4-layer multi-tenant isolation (`TenantContext` + SQLAlchemy ORM query guard + insert stamping), Argon2id password hashing, JWT realm separation (`tenant` vs `platform`), rotating refresh tokens with reuse-family revocation, TOTP MFA, immutable audit logging, M01 Organisation APIs, M10 Administration & RBAC APIs, M12 Platform Console bootstrap APIs, MySQL 8.4 seed CLI, and `pytest` unit + MySQL 8.4 isolation test suites.
- **Frontend (`frontend/`):** React 18 + TypeScript + Tailwind CSS white-background + gradient enterprise UI shell with collapsible 12-module sidebar, live Company Switcher (`X-Company-Id`), Light/Dark theme toggle, Tenant & Platform Login, Organisation Management, Administration & RBAC, and Platform Console screens.

## [0.1.0-foundation] - 2026-12-14
### Added
- Initialized Git repository on `main` branch with `.gitignore` and root `README.md`.
- Completed Month 1 Foundation & Architecture documentation suite (PART 20 Tasks 1–10):
  - Product & Business Discovery (`PRODUCT_REQUIREMENTS.md`, `BUSINESS_REQUIREMENTS.md`, `REFERENCE_ANALYSIS.md`).
  - System, Security, Multi-Tenant Isolation, Module Dependency Map, and ADR Log (`SYSTEM_ARCHITECTURE.md`, `SECURITY_ARCHITECTURE.md`, `TENANT_ISOLATION_DESIGN.md`, `MODULE_DEPENDENCY_MAP.md`, `TECHNICAL_DECISIONS.md`).
  - MySQL 8.4 LTS Database Architecture, ER Diagrams, executable DDL (`DATABASE_SCHEMA.sql`), Index Strategy, and Migration Guide.
  - REST API Standards (`API_DOCUMENTATION.md`) and Premium UI/UX Design System (`UI_UX_GUIDELINES.md`).
  - 12-Month Development Roadmap, Module Status Tracker, QA & Testing Plan, Deployment Guide, Backup & Recovery Plan, Known Issues, and Release Notes.
