# RSR TECH ERP — Complete 28-Page Reference PDF Feature Analysis & Gap Matrix

**Source Reference:** `docs/references/2026-12-09 21-25-24.pdf` (28 image pages, 65.8 MB, Mossie ERP / `astra-erp.londonstreetstore.com` functional reference)  
**Audit Date:** 2026-12-14  
**Status:** Complete (All 28 of 28 pages visually inspected)

> [!NOTE]
> Per RSR TECH ERP IP & originality rules, zero proprietary source code, branding, or assets are copied. Every capability identified in the 28-page reference is mapped into original RSR TECH ERP architecture (React + TypeScript + Tailwind CSS, Python FastAPI, MySQL 8.4 LTS).

---

## 1. Page-by-Page Inventory (All 28 Pages)

| Page | Reference Screen | Module | Key Capabilities Observed |
|---|---|---|---|
| **01** | Modules Launcher (`/apps`) | Shell / Workspace | 9-card Enterprise Module Launcher grid, Company Switcher (`FY 2026-2027`), Global Search (`Ctrl+K`), Currency pill, `+ Create`, User seat bar (`8/100 users`), Bottom status bar |
| **02** | Sidebar & Company Switcher Close-up | Shell / Organisation | `SWITCH COMPANY` popover, `Tenant Console >`, 9 Enterprise Modules, Enterprise plan badge, seat quota progress bar + `Billing` link |
| **03** | Supply Chain Dashboard (`/supply-chain/dashboard`) | Inventory | Quick actions (`+ New Sales Order`, `New Purchase Order`, `New Goods Receipt`, `New Adjustment`), Low Stock Items (Reorder Warning table with RM/SFG/FG SKUs), Recent Supply Chain Orders tabs (`Sales Orders`, `Material Req.`, `Purchase Orders`) |
| **04** | New Item / Product Form (`/inventory/items/create`) | Inventory | Radio selectors (`Goods/Service`, `Single/Variants`, `Trade/Manufacture`), Primary Details (`Item Name`, `SKU`, `Unit`, `Material Type`, `Brand`, `Manufacturer`), Sales & Purchase Info (`Selling Price`, `Sales Account`, `Cost Price`, `Purchase Account`), Taxation (`HSN Code`, Preferred Vendor) |
| **05** | Warehouses Master (`/inventory/warehouses`) | Inventory | Split-screen Warehouse Directory + inline New Warehouse form (`Code`, `Name`, `Address`, `Set as default warehouse`, `ACTIVE` status, Edit/Delete actions, stage warehouses RM/WIP/FG) |
| **06** | Inventory > Store > Material Requirements | Inventory / Store | Expanded `Store` submenu (`Material Requirements`, `MRP & Shortage Analysis`, `Material Requests (Prod)`, `Dispatch Orders`, `Transporters Master`); auto-numbered `MR-YYYY-XXXX` table |
| **07** | MRP & Shortage Analysis | Inventory / Mfg | Multi-level BOM explosion (`Demanded vs Available`, `Scope: ALL Pending Material Requirements`), warehouse-level stock breakdown, multi-select checkboxes for bulk PR/PO/WO generation |
| **08** | Suppliers Directory (Left/Center) | Procurement | Purchase sidebar (`Vendors`, `Purchase Savings Dashboard`, `Purchase Requests`, `Pending PR Items`, `RFQs & Tenders`, `Purchase Orders`, `Landed Cost Vouchers`, `Vendor Bills`, `Bill Matching`, `Vendor Payments`, `Advance Payments`, `Purchase Returns`, `GRN` → `Pending GRNs`) |
| **09** | Suppliers Directory (Full Width) | Procurement | 3 KPI cards (`Total Suppliers`, `Active Suppliers`, `Total Outstanding Payable`), `+ NEW` CTA, search & sort toolbar, status badges (`Active`), vendor codes (`VEND-XXXX`) |
| **10** | Add New Supplier / Vendor (Top) | Procurement | `New Supplier Master Sheet`: Basic Info (`Name`, `Company/Trade Name`, `Auto Code`, `Status`), Contact & Tax (`GSTIN`, `PAN`, `Deduct TDS` checkbox), Primary Contact (`Phone`, `Email`), Banking (`Bank Name`, `Account No`, `IFSC/SWIFT`, `Payment Terms`, `Opening Balance`) |
| **11** | Add New Supplier / Vendor (Bottom) | Procurement | Address Details (`Primary Office`, `Billing Address`, `Shipping/Dispatch Warehouse Address`), `Opening Balance Type` (`Cr/Dr`) auto-posted on Day 1 of FY |
| **12** | RFQ Purchase Savings Dashboard | Procurement | `TOTAL SAVINGS` KPI (`Cost Saved via RFQ`), `Filters & Parameters` date range, `Monthly Savings Trend` chart |
| **13** | Purchase Orders (`/purchase/orders`) | Procurement | `+ Create Purchase Order`, PO listing (`PO-YYYY-NNNNNN`, Supplier, `Ref Document` Direct/PR/RFQ, Dates, Subtotal, Total Tax, Grand Total, `Last Reminder`, Status, Bell/View/More actions) |
| **14** | Production Dashboard (View 1) | Manufacturing | 8-step `MFG FLOW` process stepper (`1 Work Centers → 2 Routings → 3 BOMs → 4 Production Orders → 5 Schedules → 6 Shop Floor (MES) → 7 WIP Tracking → 8 Quality Control`), Horizon filter (`Today / This Week / This Month`), 6 KPI cards (`Active Orders`, `Planned Today`, `In Progress`, `Completed Today`, `Pending QC`, `Material Blocked`), `Action Center` + `Exception Engine` |
| **15** | Production Dashboard (View 2) | Manufacturing | Full sidebar (`Execution`, `Quality Management`, `Subcontracting`, `Engineering`, `Performance`, `Machine Maintenance`, `Advanced Planning`), Action Center rows (`Overdue Orders`, `Material Blockers` with Priority/Status/`View →`) |
| **16** | HRMS Dashboard (Top) | HR & Payroll | `Web Punch Station` (live clock, `Clock-In`, `Request WFH`, `Regularize Punch`, 7-day log), `Assigned Leave Plan` (`+ Apply Leave`, `$ Encashment`), `Pending Approvals` tabs (`Leaves`, `WFH`, `Punches`, `Expenses` with inline status dropdown), `Current Shift Details` (weekly SUN–SAT grid) |
| **17** | HRMS Dashboard (Scrolled) | HR & Payroll | `+ Shift Change`, `+ Overtime` buttons on Current Shift card, `Late Arrivals (Last 7 Days)` widget |
| **18** | HR Settings / Legal Entities (`HRMS Masters`) | HR & Payroll | Expanded `HRMS Masters` (`Org Structure`, `Salary Structure`, `Leave Structure`, `Shift Roster`, `Penalization Policy`, `Asset Management`, `Document Master`, `Holiday Calendar`, `Expense Master`, `Offboarding Policies`), `Legal Entities` & `Business Units` tabs |
| **19** | Accounting Dashboard (Left) | Finance | Full Accounting sidebar (`Dashboard`, `Chart of Accounts`, `Cost Centers`, `Ledger Groups`, `Fixed Asset Register`, `Asset Categories`, `Depreciation`, `Asset Disposals`, `Asset Write-offs`, `Asset Revaluations`, `Budgets`, `Journals`, `Pending Approvals`, `Posting Failures`) |
| **20** | Accounting Dashboard (Full) | Finance | `LIVE` period comparison strip, 4 KPIs (`Total Revenue`, `Total Expenses`, `Net Accounting Profit`, `Cash & Bank Liquidity` with `Reconcile >`), `Income vs Expense` 6-month trend (`Gross Profit`, `Direct Income`, `Cost of Sales`, `P&L Statement →`), `Pending Approvals`, Period pills (`MTD / Last Month / QTD / YTD / Custom`), Company & Cost Center filters, `+ New Journal`, `Export` |
| **21** | Projects Executive Dashboard (View 1) | Projects | 4 KPIs (`Active Projects`, `Budget Consumed`, `Hours Tracked`, `Overdue Milestones & Defects` with `Approved (Unbilled)`), `Defects Distribution` (Critical/High/Medium/Low + Resolution Ratio), `Upcoming Milestones`, `Active Projects & Health` table, `Team Workload Distribution` table |
| **22** | Projects Executive Dashboard (View 2) | Projects | Full-width confirmation of Projects sidebar (`Executive Dashboard`, `Projects`, `Milestones`, `Tasks`, `Timesheets`, `Reports`) and action buttons (`Filter`, `Export`, `Reports`, `Projects Directory`) |
| **23** | Platform Console Dashboard (Sidebar) | Platform SaaS | Dedicated Super-Admin console: `Overview (Dashboard)`, `Sales (Demo Requests)`, `Customers (Tenants, Usage Limits)`, `Billing (Plans, Add-on Prices, Payment Gateway, Currencies)`, `System (Audit Log)` |
| **24** | Platform Console Dashboard (Full) | Platform SaaS | 4 KPIs (`Total Tenants`, `Active`, `On Trial`, `Suspended`), `Needs Attention` (`New demo requests` badge, 7-day expiring trials), `Recent console activity` (`WHEN / WHO / ACTION / TENANT`) |
| **25** | Tenant Console Navigation (`/dashboard`) | Tenant Admin | Expanded `Tenant Console`: `Platform Console`, `Subscriptions`, `Payment Terms`, `Notification Master`, `Email & SMTP Setup`, `WhatsApp Web Setup`, `GST & E-Invoice Setup`, `Meta Lead Ads Setup`, `Twilio Telephony Setup` |
| **26** | Executive Dashboard (Transition) | BI / Executive | 7 KPI cards (`Net Profit`, `Open Production Orders`, `Open Sales Orders`, `Outstanding Invoices`, `Open Leads`, `Low Stock Items`, `Cash & Bank`), `Leads by Status` donut chart, `Receivables vs Payables` bar chart, cross-module `Pending Approvals` queue |
| **27** | Modules Directory (`/apps`) | Shell / Workspace | Full 9-module launcher grid + bottom status bar (`Tenant`, `FY 2026-2027`, `Audit Logs`, `Shortcut: Ctrl K`, live IST clock) |
| **28** | Executive Dashboard (Steady `/dashboard`) | BI / Executive | Full Executive Dashboard with `Customize`, Date range & Company filters, 7 live KPIs, charts, and cross-module approval inbox |

---

## 2. Complete Feature Matrix & Gap Analysis (RSR TECH ERP vs. 28-Page PDF)

| Module | Feature | Category | User Role | Workflow | Current Status |
|---|---|---|---|---|---|
| **Global Shell** | 9-Card Modules Launcher (`/app/modules`) | Core | All Tenant Users | Launch any authorised module from workspace home | **Gap → Implementing Now** |
| **Global Shell** | Command Palette (`Ctrl+K`) + `+ Create` Menu + Breadcrumbs + Status Bar | Core | All Tenant Users | Press `Ctrl+K` to jump to modules/actions; view active FY, seat usage, live clock | **Gap → Implementing Now** |
| **Global Shell** | Multi-Company Switcher (`X-Company-Id`) | Core | All Tenant Users | Switch company context cleanly across all API calls | **Implemented & Tested** |
| **Tenant Console** | Integration & Tenant Config Hub (Subscriptions, Payment Terms, SMTP, WhatsApp, GST/E-Invoice, Meta Lead Ads, Telephony, Notification Master) | Administrative / Integration | Tenant Admin | Configure & persist tenant-level settings & integrations in MySQL | **Gap → Implementing Now** |
| **Executive Dashboard** | 7 Executive KPIs + Leads by Status + AR vs AP + Cross-Module Pending Approvals + Export | Reporting | Executive / Admin | Real-time MySQL roll-ups across Finance, Sales, Mfg, Inventory, CRM, HR | **Implemented (Enhancing)** |
| **Inventory & Store** | Supply Chain Dashboard (Low Stock Reorder Warnings + Recent SO/PO/MR) | Core | Inventory / Ops | Live stock vs reorder-level warnings & quick-create actions | **Implemented (Enhancing)** |
| **Inventory & Store** | Enhanced Product Master (`Goods/Service`, `Single/Variants`, `Trade/Manufacture`, `Material Type`, `HSN`, GL accounts) | Core | Inventory Manager | Create/manage products with tax & accounting mapping | **Implemented (Enhancing)** |
| **Inventory & Store** | Multi-Warehouse Directory + Default Warehouse | Core | Warehouse Manager | Manage RM, WIP, FG, Main warehouses with default toggle | **Implemented & Tested** |
| **Inventory & Store** | Material Requirements & MRP Shortage Analysis (BOM Explosion vs Stock) | Advanced | Store / Planner | Explode pending demand against warehouse stock to identify shortages | **Gap → Implementing Now** |
| **Procurement** | Suppliers Directory + Full Master (`GSTIN`, `PAN`, `TDS`, Bank/IFSC, Addresses, Opening Balance) | Core | Procurement Manager | Register & manage suppliers with tax/bank/ledger fields | **Implemented (Enhancing)** |
| **Procurement** | RFQ Purchase Savings Dashboard + PO Listing + 3-Way Match (PO → GRN → Bill) | Core / Reporting | Procurement Manager | Track RFQ savings, create POs, receive GRNs, post bills | **Implemented (Enhancing)** |
| **Manufacturing** | 8-Stage `MFG FLOW` Stepper + 6 Production KPIs + Action Center / Exception Engine | Core / Automation | Production Manager | Navigate Work Centers→Routings→BOMs→Orders→Schedules→MES→WIP→QC; resolve Overdue/Material-Blocked alerts | **Gap → Implementing Now** |
| **HR & Payroll** | HRMS Web Punch Station (Live Clock, Clock-In/Out, WFH, Regularize) + Shift Details + Pending Approvals (Leaves/WFH/Punches/Expenses) | Core | Employee / HR Manager | Self-service punch/leave/WFH + manager inline approvals + Payroll run | **Implemented (Enhancing)** |
| **Finance** | Accounting Dashboard (`LIVE` KPIs, Period Pills, Cost Center Filter, Income vs Expense, CoA, Journals, Fixed Assets, Budgets, P&L, Balance Sheet) | Core | Finance Manager / CFO | Double-entry posting, reversals, period locking, financial statements | **Implemented & Tested** |
| **Projects** | Projects Executive Dashboard (4 KPIs, Defects Distribution, Team Workload, Milestones, Timesheets, Tasks) | Core / Reporting | Project Manager | Track budget vs hours, defects by severity, team workload, unbilled hours | **Implemented (Enhancing)** |
| **CRM & Sales** | Leads, Opportunities, Customers, Support Tickets, Quotations, Sales Orders, Invoices, Payments | Core | Sales / CRM | Full Lead → Opportunity → Quote → SO → Delivery → Invoice → Payment → GL | **Implemented & Tested** |
| **Platform Console** | SaaS Super-Admin Console (Tenants, Demo Requests, Plans, Add-on Prices, Usage Limits, Payment Gateway, Currencies, Audit Log) | Administrative | Platform Owner | Separate `/platform` realm managing tenants, plans, demo requests & audit logs | **Implemented (Enhancing)** |
