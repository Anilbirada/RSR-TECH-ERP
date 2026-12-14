# RSR TECH ERP — Module Dependency Map

**Document Owner:** Agent 04 (ERP Architect), Agent 05 (CRM Architect), Agent 09 (Backend Lead)  
**Version:** 1.0.0-foundation  
**Status:** Under Review

---

## 1. High-Level Dependency Graph

```mermaid
flowchart TD
    M12["M12: Platform Console (SaaS)"] --> M01["M01: Organisation Management"]
    M01 --> M10["M10: Administration, RBAC & Approvals"]
    M10 --> M03["M03: Finance & Accounting"]
    M10 --> M04["M04: Inventory & Warehouse"]
    M10 --> M02["M02: HR & Payroll"]
    M10 --> M09["M09: CRM"]

    M09 --> M05["M05: Sales Management"]
    M05 --> M04
    M05 --> M03

    M06["M06: Procurement & Purchase"] --> M04
    M06 --> M03

    M07["M07: Manufacturing & Production"] --> M04
    M07 --> M06
    M07 --> M03

    M02 --> M03

    M08["M08: Project Management"] --> M02
    M08 --> M05
    M08 --> M06
    M08 --> M03

    M01 & M02 & M03 & M04 & M05 & M06 & M07 & M08 & M09 --> M11["M11: BI & Executive Reporting"]
```

---

## 2. Explicit Cross-Module Integration Contracts

| Source Module | Target Module | Trigger Event / Operation | Service Contract & Transactional Effect |
|---|---|---|---|
| **M09 CRM** | **M05 Sales** | Lead Converted / Opportunity Won | Creates or links `Customer` master; generates draft `SalesQuotation` or `SalesOrder` carrying customer pricing & credit limit. |
| **M05 Sales** | **M04 Inventory** | Sales Order Confirmed / Delivery Posted | Reserves stock (`stock_reservations`); on Delivery Note posting, issues stock (`stock_ledger_entries`) and calculates COGS. |
| **M05 Sales** | **M03 Finance** | Delivery Posted / Invoice Posted / Payment Received | Delivery posts `Dr COGS / Cr Inventory`; Invoice posts `Dr AR / Cr Revenue & Tax Payable`; Payment Receipt posts `Dr Bank/Cash / Cr AR`. |
| **M06 Procurement** | **M04 Inventory** | GRN Accepted (Post-QC) / Purchase Return | Creates `STOCK_RECEIPT` in `stock_ledger_entries`, updates weighted-average/FIFO valuation and batch/serial records. |
| **M06 Procurement** | **M03 Finance** | GRN Posted / Vendor Bill Posted / Payment Made | GRN posts `Dr Inventory / Cr GRNI Accrual`; 3-way matched Vendor Bill posts `Dr GRNI & Tax Input / Cr AP`; Payment posts `Dr AP / Cr Bank/Cash`. |
| **M02 HR** | **M02 Payroll** | Payroll Period Run | Aggregates verified `attendance_logs`, approved `leave_applications` (LOP), `overtime`, and `salary_structures` into `payroll_slips`. |
| **M02 Payroll** | **M03 Finance** | Payroll Approved & Posted | Posts `Dr Salary & Employer Contribution Expense / Cr Statutory Payables & Net Payroll Payable`; disbursement clears `Payroll Payable / Bank`. |
| **M07 Manufacturing** | **M04 Inventory** | Work Order Released / Consumption / FG Receipt | Reserves raw materials; issues raw materials to WIP (`PRODUCTION_ISSUE`); receives finished goods (`PRODUCTION_RECEIPT`) & logs scrap. |
| **M07 Manufacturing** | **M06 Procurement** | MRP Shortage Detected | Auto-generates `PurchaseRequest` for net material shortages below reorder/lead-time thresholds. |
| **M07 Manufacturing** | **M03 Finance** | Material Issue / Operation Costing / FG Receipt | Posts `Dr WIP / Cr Raw Material Inventory`; absorbs work-centre labour/overhead; on FG receipt posts `Dr Finished Goods / Cr WIP & Variance`. |
| **M08 Projects** | **M03 Finance** | Timesheet Approved / Expense Approved / Milestone Billed | Tags all labour cost, direct purchases, expenses, and milestone invoices to the project's `cost_centre_id` for real-time P&L & profitability. |
| **All Modules** | **M10 Admin** | Approval Required / CRUD Mutation | Routes through `ApprovalWorkflowEngine` and writes immutable `audit_logs`. |
| **All Modules** | **M11 Reporting** | Dashboard & Report Queries | Read-only optimised queries (or read replica) aggregating real transactional tables filtered by company, branch, dept, BU, FY, and date range. |

---

## 3. Anti-Circularity Rules

- **Finance (`M03`)** is a foundational sink module: it never imports or calls `Sales`, `Procurement`, `Manufacturing`, `HR`, or `Projects` directly. All operational modules call `FinancePostingService` with structured `PostingRequest` DTOs.
- **Inventory (`M04`)** never calls `Sales`, `Procurement`, or `Manufacturing` directly; those modules call `InventoryLedgerService`.
- **Reporting (`M11`)** is strictly read-only and never mutates operational tables.
