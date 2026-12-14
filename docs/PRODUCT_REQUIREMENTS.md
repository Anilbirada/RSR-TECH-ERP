# RSR TECH ERP — Product Requirements Document (PRD)

**Document Owner:** Agent 02 (Product Manager) & Agent 01 (CTO)  
**Version:** 1.0.0-foundation  
**Status:** Under Review (Month 1 Architecture Gate)  
**Database Engine:** MySQL 8.4 LTS (Exclusive)  
**Release 1 AI Policy:** AI Agents and AI-powered dashboards are explicitly excluded from Release 1.

---

## 1. Product Vision & Strategic Positioning

**RSR TECH ERP** is a unified, commercially deployable Enterprise Resource Planning (ERP), Customer Relationship Management (CRM), and Multi-Tenant SaaS Business Management platform engineered for global businesses.

### Core Differentiators
1. **True Process Unification:** Single transactional backbone connecting CRM, Sales, Inventory, Procurement, Manufacturing, Projects, HR/Payroll, and Double-Entry Accounting.
2. **Industry Configurability:** Configurable workflows, custom fields, multi-company hierarchies, and modular activation supporting 15 target industry verticals without hardcoded single-industry assumptions.
3. **Enterprise Financial & Inventory Rigour:** Immutable posted general ledger entries (`DECIMAL` precision), traceable stock ledger with negative-stock guards, three-way procurement matching, and period-closing controls.
4. **Dual-Plane SaaS Architecture:** Clean separation between the **Tenant Business Application** and the **Platform Owner Console** with strict tenant isolation.
5. **Premium Modern Interface:** White-background, vibrant-gradient enterprise visual identity with bold typography, high-visibility KPIs, and full desktop/tablet/mobile responsiveness.

---

## 2. Target Markets & Industry Configurability

| Segment / Industry | Primary Active Modules | Key Configuration Profiles |
|---|---|---|
| Small & Medium Businesses | Org, Finance, Sales, Inventory, CRM, HR | Single company, simplified chart of accounts, standard approvals |
| Large & International Enterprises | All 12 Modules | Multi-company, intercompany, multi-currency, multi-level RBAC, dedicated DB option |
| Manufacturing | Inventory, Procurement, Manufacturing, Finance, HR | Multi-level BOM, Work Centres, MRP, Shop-floor WIP, Quality, Maintenance |
| Retail, Wholesale & Distribution | Inventory, Sales, Procurement, CRM, Finance | Multi-warehouse, batches/serials, FEFO, price lists, barcode/QR, dispatch |
| Construction & Engineering | Projects, Procurement, Inventory, HR, Finance | Project budgets, milestones, timesheets, site warehouses, subcontracting |
| IT, Software & Professional Services | CRM, Projects, HR/Payroll, Finance | Retainers, timesheet billing, profitability tracking, OKRs, support SLAs |
| Healthcare, Education & Hospitality | Org, HR/Payroll, Inventory, Procurement, Finance, CRM | Shift rosters, expiry/batch tracking, fixed assets, service billing |
| Logistics | Inventory, Sales, Procurement, Fleet/Transporters, Finance | Transporter master, dispatch orders, shipment tracking, landed cost |

---

## 3. User Personas

| Persona ID | Role | Primary Workspace | Key Goals |
|---|---|---|---|
| P-01 | Platform Super Admin | Platform Console | Provision tenants, manage plans/subscriptions, monitor platform health, configure global gateways |
| P-02 | Group CEO / Executive | Global Executive Dashboard | Monitor real-time cross-company revenue, profit, cash, AR/AP, production, and project health |
| P-03 | CFO / Finance Controller | Finance & Accounting | Maintain Chart of Accounts, approve journals, reconcile banks, close fiscal periods, produce statutory reports |
| P-04 | Inventory & Warehouse Manager | Inventory & Warehouse | Control stock accuracy, manage receipts/transfers/reservations, track batches/serials/expiry, resolve MRP shortages |
| P-05 | Procurement Manager | Procurement & Purchase | Manage suppliers, run RFQs/tenders, approve POs, enforce 3-way matching (PO -> GRN -> Bill) |
| P-06 | Sales & CRM Director | CRM & Sales | Track lead-to-cash pipeline, manage quotations/orders, enforce credit limits, review conversion analytics |
| P-07 | Plant / Production Manager | Manufacturing & Production | Schedule work orders, monitor shop-floor WIP, resolve Action Center exceptions, enforce QC & maintenance |
| P-08 | HR & Payroll Manager | HR & Payroll | Manage employee lifecycle, shifts, biometric attendance, leave approvals, compliant payroll runs |
| P-09 | Project Director | Project Management | Track project budgets, milestones, team workload, timesheets, defects, and project profitability |
| P-10 | Tenant IT Administrator | Administration | Configure companies/branches, RBAC roles, approval policies, custom fields, integrations, audit reviews |
| P-11 | Employee / Field Sales Rep | Web Self-Service & Mobile App | Clock in/out, apply for leave, view payslips, log CRM activities, approve pending workflows |

---

## 4. Functional Module Scope (12 Primary Modules)

1. **M01 — Organisation Management:** Multi-org, multi-company, legal entities, branches, business units, departments, locations, fiscal years, financial periods, intercompany links, company switcher.
2. **M02 — HR and Payroll:** Employee master & lifecycle, attendance (clock-in/out, biometric, WFH, regularisation), leave management, shifts & rosters, salary structures & payroll processing, payslips, recruitment/ATS, performance/OKRs, expenses, employee assets, HR dashboard.
3. **M03 — Finance and Accounting:** Double-entry GL, Chart of Accounts, Journal Entries, Cost/Profit Centres, AR (invoices, receipts, credit notes, ageing), AP (vendor bills, payments, debit notes, ageing), Banking & reconciliation, Fixed Assets & depreciation, Budgets vs Actual, statutory reports (Trial Balance, P&L, Balance Sheet, Cash Flow).
4. **M04 — Inventory and Warehouse:** Product master (goods/services, variants, HSN/SAC, tax/account links), multi-warehouse & bin locations, stock receipts/issues/transfers/adjustments/reservations, traceable stock ledger, serial/batch/FEFO/expiry tracking, barcode/QR, MRP & shortage analysis, stock valuation & audits.
5. **M05 — Sales Management:** Enquiries, quotations, price lists, customer-specific pricing, sales agreements, sales orders, approvals, fulfilment, delivery notes, dispatch & tracking, customer invoices, returns, credit notes, commissions, targets, forecasts.
6. **M06 — Procurement and Purchase:** Supplier directory (GSTIN/PAN/bank/payment terms), purchase requests, RFQs, tenders, vendor quotations & comparison, purchase orders, landed cost vouchers, GRNs, vendor bills, 3-way matching, payments, returns, procurement dashboard.
7. **M07 — Manufacturing and Production:** Work centres, routings, multi-level BOMs, operations, production/work orders, scheduling, shop-floor execution, material consumption & WIP, finished goods receipt, scrap, production costing, MRP/capacity planning, QC inspections & non-conformance, preventive/breakdown maintenance, Action Center.
8. **M08 — Project Management:** Projects, client assignment, budgets, milestones, tasks/subtasks/dependencies, team allocation & workload, timesheets, project expenses, defect/issue tracking, profitability, Executive Project Dashboard.
9. **M09 — Complete CRM:** Leads (capture, scoring, qualification, conversion), individual/corporate customers & contacts, credit limits, opportunities & custom pipelines, marketing campaigns, support tickets & SLAs, customer success & renewals.
10. **M10 — Administration:** Users, hierarchical RBAC roles & permissions, scope restrictions (company/branch/dept), approval policy engine, notification templates, custom fields & forms, document management, import/export, integrations, audit logs.
11. **M11 — Business Intelligence and Reporting:** Global Executive Dashboard, module dashboards, drill-down to source transactions, multi-dimensional filters (company, branch, dept, BU, FY, date range), PDF/Excel/CSV export, scheduled reports.
12. **M12 — Platform Console & SaaS Management:** Separate platform owner portal: dashboard, demo requests, tenant lifecycle (register/activate/suspend), subscription plans, add-on pricing, usage limits, payment gateways, currency master, billing, notification master, SMTP/WhatsApp/GST/Meta Lead Ads/Telephony setup, platform audit log.

---

## 5. Non-Functional Requirements (NFRs)

| Category | Requirement | Verification Target |
|---|---|---|
| **Database** | MySQL 8.4 LTS InnoDB exclusively; `DECIMAL(18,4)` for money/quantities; UTC timestamps | Schema lint + migration tests |
| **Tenant Isolation** | Zero cross-tenant leakage across shared-DB, DB-per-tenant, and dedicated instances | Automated cross-tenant penetration tests |
| **Financial Integrity** | Every posted journal balances (`SUM(debit) == SUM(credit)`); posted records immutable | DB constraints + service unit/integration tests |
| **Inventory Integrity** | Every movement writes an append-only stock ledger entry; configurable negative-stock block | Concurrency & race-condition tests |
| **Performance** | P95 API response < 300 ms for transactional endpoints; < 1.5 s for executive dashboard queries | Load testing (Month 11) |
| **Security** | Argon2id password hashing, JWT + rotating refresh tokens, TOTP MFA, backend-enforced RBAC | Security review + OWASP test suite |
| **Availability & DR** | Automated daily full + binlog PITR backups; RPO <= 15 min, RTO <= 2 hours | Tested restore drill |
| **Accessibility & UI** | WCAG 2.1 AA contrast, keyboard navigation, light/dark themes, responsive 360px–2560px | UI/E2E & visual review |

---

## 6. Requirements Traceability Matrix (RTM — Summary)

| Req ID | Module | Workflow / Capability | Target Month | Acceptance Gate |
|---|---|---|---|---|
| REQ-001 | M12 | Tenant provisioning, isolation & subscription limits | Month 2 & 9 | Cross-tenant isolation suite passes |
| REQ-002 | M01 | Multi-company hierarchy, fiscal periods & company switcher | Month 2 | Company-scoped queries verified |
| REQ-003 | M10 | Granular RBAC (Platform -> Record) & Audit Log | Month 2 | Unauthorized access returns 403 + logged |
| REQ-004 | M03 | Double-entry GL, AR, AP, Banking, Fixed Assets, Period Close | Month 3 | Trial Balance = 0 diff; posted immutability verified |
| REQ-005 | M04 | Products, Warehouses, Stock Ledger, Batch/Serial/FEFO | Month 4 | Stock summary reconciles 100% with ledger |
| REQ-006 | M06 | PR -> RFQ -> PO -> GRN -> 3-Way Match -> Vendor Payment | Month 4 | Workflow B end-to-end passes |
| REQ-007 | M09/M05 | Lead -> Opportunity -> Quote -> SO -> Delivery -> Invoice -> Receipt | Month 5 | Workflow A end-to-end passes |
| REQ-008 | M02 | Employees, Attendance, Leave, Shifts, Payroll -> GL | Month 6 | Workflow E end-to-end passes |
| REQ-009 | M07 | Multi-level BOM, MRP, Work Orders, WIP, QC, Maintenance | Month 7 | Workflow D end-to-end passes |
| REQ-010 | M08 | Projects, Budgets, Tasks, Timesheets, Expenses, Profitability | Month 7 | Workflow F end-to-end passes |
| REQ-011 | M10/M01 | Workflow Approval Engine, Multi-currency, Custom Fields | Month 8 | Multi-step approval & FX posting tests pass |
| REQ-012 | M11/M12 | Executive BI Dashboard, Exports, Full Platform Console | Month 9 | Real-DB KPI reconciliation & export tests pass |
| REQ-013 | Mobile | React Native Android & iOS (ESS, Approvals, CRM, Sales) | Month 10 | API parity, auth & offline conflict tests pass |
| REQ-014 | Ops/QA | Full regression, load, security, backup/restore & Go-Live | Month 11–12 | Zero critical/high findings; DR drill passed |
