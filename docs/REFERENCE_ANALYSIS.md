# RSR TECH ERP — Reference Analysis (Mossie ERP & Enterprise Benchmarks)

**Document Owner:** Agent 03 (Business Analyst) & Agent 04 (ERP Architect)  
**Version:** 1.0.0-foundation  
**Status:** Preliminary Mapping (Pending 28-Page PDF Attachment Inspection)

> [!IMPORTANT]
> **Audit Transparency Notice:** Upon inspecting the repository (`e:\anil erp`) and the prompt workspace, the 28-page Mossie ERP reference PDF was **not present** in the workspace directory or attached as a file. In accordance with governance rule #13 and Task 2 ("Do not assume the reference screenshots prove backend functionality"), this document maps all functional capabilities explicitly specified in the Master Prompt as the baseline reference model, and flags page-by-page PDF verification in [KNOWN_ISSUES.md](KNOWN_ISSUES.md) (`KI-001`) so it can be reconciled immediately once the PDF is placed in `docs/references/`.

---

## 1. Mapped Reference Capabilities (Mossie ERP Functional Baseline)

| Reference Area | Observed / Required UI & Operational Capability | Mapped RSR TECH ERP Module | Original Backend Implementation Required |
|---|---|---|---|
| **Enterprise Module Directory** | Central module switcher and collapsible left sidebar with grouped submenus | Shell / Navigation (All Modules) | Role-filtered navigation manifest API (`/api/v1/auth/navigation`) |
| **Company Switcher** | Top-bar selector switching active company context without re-login | M01 — Organisation | JWT/session company context validation + `X-Company-Id` enforcement |
| **Inventory & Supply Chain Dashboards** | Stock KPIs, low-stock alerts, warehouse stock breakdown, material requirements | M04 — Inventory & Warehouse | Real-time aggregations over `stock_balances` & `stock_ledger_entries` |
| **Products & Warehouses** | Goods/services, variants (size/colour), HSN/SAC, SKU, multi-warehouse directory | M04 — Inventory & Warehouse | Full relational product/variant/warehouse schema with bin locations |
| **MRP & Shortage Analysis** | Material requirements calculation, shortages, material requests, reservations | M04 & M07 — Inventory / Mfg | Deterministic MRP engine exploding multi-level BOMs against stock & open POs |
| **Vendor & Supplier Directory** | Supplier codes, trade names, GSTIN, PAN, billing/shipping addresses, bank/IFSC/SWIFT | M06 — Procurement | Supplier master with tax/bank validation and opening balance GL link |
| **Procurement Workflows & Savings** | PRs, pending PR items, RFQs, tenders, vendor quotes, POs, GRNs, pending GRNs, savings KPIs | M06 — Procurement | Full P2P state machine with 3-way matching and variance tracking |
| **Production Dashboard & Action Center** | Active/planned/in-progress/completed/overdue/material-blocked orders, QC pending, yield, exception Action Center | M07 — Manufacturing | Real-time production order & exception tracking with severity/owner/SLA |
| **Work Centres & BOMs** | Work centres, routings, multi-level BOMs, operations, machine maintenance | M07 — Manufacturing | Recursive BOM tables with cycle detection and costing roll-ups |
| **HR Dashboard & Settings** | Present/absent/late counts, pending leave & attendance corrections, shift status, overtime, payroll status | M02 — HR & Payroll | Live attendance logs, shift rosters, leave ledger, payroll calculation engine |
| **Accounting Dashboard & Fixed Assets** | Cash/bank, AR/AP, P&L, balance sheet, fixed asset register & depreciation | M03 — Finance & Accounting | True double-entry GL with immutable postings and automated sub-ledger journals |
| **Project Executive Dashboard** | Active/completed projects, budget consumed, hours tracked, overdue milestones, critical defects, workload, health | M08 — Project Management | Live roll-ups from tasks, timesheets, expenses, defects, and project budgets |
| **Platform Console (SaaS Admin)** | Separate owner console: Demo requests, tenants, activation/suspension, plans, add-ons, usage limits, billing, gateways, SMTP/WhatsApp/GST/Meta/Telephony | M12 — Platform Console | Dedicated platform auth realm, audited privileged access, usage metering |

---

## 2. Additional Enterprise Capabilities (Beyond Reference Screenshots)

Inspired by SAP S/4HANA, Oracle Fusion Cloud, Microsoft Dynamics 365, Salesforce, and Odoo, RSR TECH ERP adds the following enterprise-grade capabilities not typically proven by reference UI screenshots:

1. **Strict Multi-Tenant Isolation Engine:** Row-level `tenant_id` enforcement + Database-per-Tenant routing + Dedicated MySQL Instance support.
2. **True Double-Entry Financial Integrity:** Database-enforced balanced journals, period-locking, reversal-only corrections, multi-currency FX revaluation, and cost/profit centre accounting.
3. **Full Order-to-Cash CRM + Sales Integration:** Lead scoring, opportunity pipelines, marketing campaigns, support SLA ticketing, customer credit-limit enforcement, and automated COGS/Revenue posting.
4. **Configurable Approval Policy Engine:** Multi-step, threshold-based, role/hierarchy-aware approval rules across Procurement, Sales, Finance, Inventory, and HR.
5. **Centralised Integration & Webhook Hub:** Encrypted credential vault, retry queues (Celery/Redis), dead-letter tracking, and audit logs for WhatsApp, GST/E-Invoice, Payment Gateways, Biometrics, Meta Lead Ads, and Telephony.
6. **Native Mobile Applications (Android & iOS):** React Native app sharing the same authenticated FastAPI backend for ESS, attendance, leave, approvals, and field CRM/sales.

---

## 3. Originality & IP Boundary

- Zero code, branding, CSS, icons, or proprietary layouts are copied from Mossie ERP, SAP, Oracle, Dynamics, Salesforce, or Odoo.
- RSR TECH ERP defines its own original brand identity, component system ([UI_UX_GUIDELINES.md](UI_UX_GUIDELINES.md)), API contracts ([API_DOCUMENTATION.md](API_DOCUMENTATION.md)), and MySQL 8.4 LTS schema ([DATABASE_SCHEMA.sql](DATABASE_SCHEMA.sql)).
