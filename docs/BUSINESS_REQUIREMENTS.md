# RSR TECH ERP — Business Requirements & End-to-End Workflows

**Document Owner:** Agent 03 (Business Analyst), Agent 04 (ERP Architect), Agent 05 (CRM Architect)  
**Version:** 1.0.0-foundation  
**Status:** Under Review

---

## 1. Core Enterprise Business Rules

### 1.1 Multi-Company & Financial Period Governance
- Every business transaction belongs to exactly one `tenant_id` and one `company_id` (and optionally `branch_id`, `department_id`, `business_unit_id`).
- Financial posting is permitted only when the transaction date falls inside an **Open** `financial_period` for that company.
- Closed periods reject new postings; reopening requires elevated Finance Controller permission and generates a mandatory audit record.

### 1.2 Accounting Non-Negotiables
- **Double-Entry Invariant:** Every posted `journal_entry` must contain at least 2 lines where `SUM(debit_base) == SUM(credit_base)` to exact `DECIMAL(18,4)` precision.
- **Immutability:** Once a `journal_entry` transitions from `DRAFT` to `POSTED`, it cannot be edited or deleted. Corrections require a linked `REVERSAL` entry and a new adjustment entry.
- **Sub-Ledger Control:** AR (`customer_invoices`), AP (`vendor_bills`), Inventory (`stock_ledger`), Payroll (`payroll_runs`), and Fixed Assets (`asset_depreciation`) automatically generate balanced GL journals via the central `PostingService`.

### 1.3 Inventory & Warehouse Governance
- **Traceable Stock Ledger:** Every stock movement (Receipt, Issue, Transfer Out/In, Production Consumption, Finished Goods Receipt, Adjustment) writes an immutable row in `stock_ledger_entries`.
- **Negative Stock Policy:** Enforced per company (`allow_negative_stock = FALSE` by default). Concurrent issues lock the relevant `stock_balances` row (`SELECT ... FOR UPDATE`) to prevent race-condition overselling.
- **Valuation Methods:** Configurable per company or product category: Weighted Average (default) or FIFO/FEFO (mandatory for batch/expiry-tracked items).

### 1.4 Approval & Idempotency Rules
- High-impact documents (Purchase Requests, Purchase Orders above threshold, Sales Discounts above threshold, Leave Requests, Payroll Runs, Journal Vouchers, Stock Adjustments) route through the configurable `ApprovalWorkflowEngine`.
- Financial postings, payment allocations, and stock movements require client/service `idempotency_key` enforcement to prevent duplicate execution under network retries.

---

## 2. End-to-End Integrated Business Workflows

### Workflow A — Lead to Revenue (Order-to-Cash)
```text
[CRM Lead] -> Qualify & Score -> Convert to [Customer + Opportunity]
  -> [Sales Quotation] (Price List / Customer Pricing)
  -> [Sales Order] (Credit Limit Check + Approval)
  -> [Stock Reservation] (Inventory)
  -> [Delivery Note / Dispatch] -> Stock Issue (Stock Ledger + COGS/Inventory GL)
  -> [Customer Invoice] -> AR Sub-ledger + Revenue/Tax GL
  -> [Payment Receipt & Allocation] -> Bank/Cash GL + AR Settlement
  -> [Executive Dashboard] (Real-time Revenue, Cash, AR Ageing updated)
```
**Failure & Recovery:** If stock is insufficient at reservation, Sales Order flags backorder / triggers Material Request to Procurement or Production. Credit limit breach blocks confirmation unless overridden by authorised Finance approver.

---

### Workflow B — Purchase to Payment (Procure-to-Pay)
```text
[Purchase Request] (Manual or MRP-generated) -> Approval
  -> [RFQ / Tender] -> [Vendor Quotations] -> [Supplier Comparison]
  -> [Purchase Order] (Approval based on value threshold)
  -> [Goods Receipt Note (GRN)] -> [Incoming Quality Inspection]
  -> [Stock Receipt] (Stock Ledger + Inventory / GRNI Accrual GL)
  -> [Vendor Bill / Supplier Invoice] -> [Three-Way Matching: PO qty/price vs GRN qty vs Bill]
  -> [Vendor Payment / Advance Allocation] -> AP Settlement + Bank/Cash GL
```
**Three-Way Matching Rule:** Variance beyond configurable tolerance (e.g. > 0% qty or > 1% price) places the Vendor Bill in `MATCH_EXCEPTION` status requiring explicit Procurement + Finance approval before posting.

---

### Workflow C — Inventory Transfer (Inter-Warehouse / Inter-Branch)
```text
[Stock Transfer Request] -> Approval
  -> [Stock Reservation] at Source Warehouse
  -> [Dispatch / Transfer Out] -> Source Warehouse Stock Deducted (In-Transit Stock Ledger)
  -> [Receipt Confirmation / Transfer In] -> Destination Warehouse Stock Added
  -> [Variance Handling] (Shortage/Damage logged & escalated if received != dispatched)
  -> [Audit Log]
```

---

### Workflow D — Manufacturing (Plan-to-Produce)
```text
[Multi-Level BOM & Routing] -> [Production Plan] -> [MRP Calculation & Shortage Analysis]
  -> Auto-generate [Material Requests / Purchase Requests] for shortages
  -> [Production Order / Work Order] -> [Material Reservation]
  -> [Shop-Floor Execution] -> [Material Consumption] (Raw Material -> WIP GL)
  -> [In-Process & Finished Quality Inspection] -> [Scrap Recording] (if any)
  -> [Finished Goods Receipt] (WIP -> Finished Goods Stock Ledger + Costing Variance GL)
  -> [Production Dashboard & Action Center Updated]
```

---

### Workflow E — Employee Payroll (Hire-to-Pay)
```text
[Employee Master] -> [Salary Structure Assignment]
  -> [Attendance Logs & Regularisations] + [Approved Leave & Overtime]
  -> [Payroll Period Preparation] (Earnings, Statutory Deductions, LOP, Reimbursements)
  -> [Payroll Review & Approval]
  -> [Payslip Generation] (PDF + Employee Self-Service)
  -> [Salary Disbursement / Bank File]
  -> [Accounting Journal Posting] (Salary Expense Dr, Statutory Payables Cr, Net Pay Payable/Bank Cr)
```

---

### Workflow F — Project Management (Plan-to-Profitability)
```text
[Project Creation] (Client, Budget, Dates, Billing Model: Fixed / T&M / Internal)
  -> [Milestones, Tasks, Subtasks & Dependencies] + [Team Allocation]
  -> [Timesheets] (Approved Hours -> Labour Cost & Billable Revenue)
  -> [Project Expenses & Direct Purchases] (Linked via Project Cost Centre)
  -> [Milestone Billing / Customer Invoice]
  -> [Defect & Issue Resolution Tracking]
  -> [Project Profitability & Executive Project Dashboard]
```
