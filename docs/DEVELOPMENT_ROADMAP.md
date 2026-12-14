# RSR TECH ERP — 12-Month Development Roadmap & Engineering Backlog

**Document Owner:** Agent 02 (Product Manager) & Agent 01 (CTO)  
**Status:** Baseline Planning Document (Release 1 excludes AI Agents & AI Dashboards)

---

## Phased Delivery Plan

| Month | Phase | Modules / Deliverables | Key Dependencies | Measurable Exit Criteria |
|---|---|---|---|---|
| **Month 1** | Product Discovery & Architecture | PRD, Business Workflows, Reference Analysis, System/Security/Tenant Architecture, MySQL 8.4 Schema, API & UI/UX Specs, QA Plan | None | All 19+ foundation docs approved in CTO Architecture Review |
| **Month 2** | Platform Foundation | Monorepo setup, Docker Compose (MySQL 8.4 + Redis + FastAPI + React), Auth/MFA, Multi-Tenant Router, M01 Organisation, M10 Users/RBAC/Audit, App Shell + Company Switcher | Month 1 Sign-off | Auth, MFA, Company Switcher, RBAC 403 tests & Cross-Tenant Isolation suite pass |
| **Month 3** | Finance Foundation | M03 Chart of Accounts, General Ledger, Journal Entries (post/reverse), Period Close, AR, AP, Banking, Fixed Assets, Financial Statements (TB, P&L, BS, CF) | Month 2 | Trial Balance diff = `0.0000`; posted journal immutability & closed-period rejection verified |
| **Month 4** | Inventory & Procurement | M04 Products/Variants, Warehouses, Stock Ledger, Transfers, Reservations, Batch/Serial/FEFO; M06 Suppliers, PR, RFQ, PO, GRN, 3-Way Match, Vendor Bills/Payments | Month 3 (GL Posting) | Workflow B (P2P) & Workflow C (Transfer) E2E pass; stock ledger reconciles 100% with GL |
| **Month 5** | Sales & CRM | M09 Leads, Customers, Opportunities, Campaigns, Support Tickets; M05 Quotations, Price Lists, Sales Orders, Deliveries, Invoices, Receipts, Credit Notes | Month 4 (Inventory + Finance) | Workflow A (Lead-to-Revenue) E2E passes; credit limits & COGS/Revenue journals verified |
| **Month 6** | HR & Payroll | M02 Employees, Attendance (Clock/Biometric/WFH), Leave Management, Shifts/Rosters, Salary Structures, Payroll Processing, Payslips -> GL, HR Dashboard | Month 3 (Finance) | Workflow E (Hire-to-Pay) E2E passes; HR Dashboard reflects live attendance/payroll records |
| **Month 7** | Production & Projects | M07 Work Centres, Multi-level BOM, MRP & Shortages, Production/Work Orders, WIP, QC, Maintenance, Action Center; M08 Projects, Tasks, Timesheets, Expenses, Defects, Profitability | Month 4 & 6 | Workflow D (Manufacturing) & Workflow F (Projects) E2E pass |
| **Month 8** | Advanced Enterprise | Configurable Approval Policy Engine, Multi-Company Intercompany Flows, Multi-Currency FX Revaluation, Custom Fields/Forms, Import/Export Engine, Integration Hub | Months 2–7 | Multi-step approval, FX gain/loss posting, CSV/Excel import error handling verified |
| **Month 9** | Reporting & SaaS Console | M11 Global Executive Dashboard (real DB KPIs + drill-down + PDF/Excel/CSV export); M12 Complete Platform Console (Tenants, Plans, Add-ons, Usage Limits, Billing, Gateways, SMTP/WhatsApp/GST/Meta/Telephony) | Months 2–8 | Executive KPIs match statutory ledgers; tenant suspension & usage limits enforced |
| **Month 10** | Mobile Applications | React Native Android & iOS apps: Auth/MFA, Dashboard, ESS, Attendance, Leave, Approvals, Field CRM & Sales, Push Notifications, Controlled Offline Sync | Month 9 APIs | Android & iOS E2E tests pass; offline conflict resolution verified |
| **Month 11** | Enterprise QA & Hardening | Full Regression, OWASP Security Pen-Test, Concurrency & Load Testing, MySQL Query Tuning, Backup & PITR Restore Drills | Month 10 | Zero critical/high security findings; P95 latency & DR RTO/RPO targets met |
| **Month 12** | Commercial Production Release | Production Cloud/On-Prem Infra, CI/CD, Observability/Alerting, User & Admin Manuals, Final Enterprise Acceptance Sign-Off | Month 11 | All PART 22 acceptance gates signed off with evidence |

---

## Mandatory 18-Step Module Execution Protocol

Every module from Month 2 onward follows the strict 18-step protocol (PART 21): Requirements -> Dependencies -> MySQL Schema -> Alembic Migrations -> Backend Models -> Business Logic -> FastAPI Endpoints -> RBAC Permissions -> React UI -> Integration -> Validation/Errors -> Automated Tests -> E2E Workflows -> Security Review -> Regression -> Docs Update -> Acceptance -> Status Promotion.
