# RSR TECH ERP — MySQL 8.4 Index Strategy

**Document Owner:** Agent 11 (Database Architect) & Agent 14 (Performance Engineer)  
**Database Engine:** MySQL 8.4 LTS (InnoDB)

---

## 1. Core Indexing Rules

1. **Tenant-First Composite Prefix:** Every secondary index on a tenant-scoped table **must** begin with `(tenant_id, ...)` or `(tenant_id, company_id, ...)` so InnoDB B-Tree lookups stay strictly inside a single tenant's leaf range.
2. **Equality Before Range:** Order composite index columns as `(tenant_id, company_id, <equality_cols>, <range_or_sort_col>)`.
   - Example: `idx_je_posting_date (tenant_id, company_id, status, posting_date)` supports fast Trial Balance & P&L date-range queries.
3. **Covering Indexes for Dashboards:** High-frequency KPI queries (Open Orders, Low Stock, AR/AP Ageing, Attendance Summary) use narrow composite indexes so InnoDB resolves counts/sums via index scans without full table scans.
4. **Avoid Over-Indexing Write-Heavy Ledgers:** `stock_ledger_entries`, `journal_entry_lines`, and `audit_logs` are limited to 2–3 targeted indexes to preserve high insert throughput.

---

## 2. Critical Query Patterns & Supporting Indexes

| Query / Report | Table | Recommended Index |
|---|---|---|
| Trial Balance / General Ledger | `journal_entry_lines` + `journal_entries` | `idx_jel_account (tenant_id, company_id, account_id, journal_entry_id)` + `idx_je_posting_date (tenant_id, company_id, posting_date, status)` |
| AR / AP Ageing Report | `sales_invoices`, `vendor_invoices` | `idx_sinv_due (tenant_id, company_id, status, due_date)` / `idx_vbill_due` |
| Stock Valuation & Movement History | `stock_ledger_entries` | `idx_sle_prod_wh_time (tenant_id, company_id, product_id, warehouse_id, posting_time)` |
| Low-Stock & Reorder Alert | `stock_balances` | `uq_stock_bal (tenant_id, company_id, warehouse_id, product_id, variant_id, batch_id)` |
| FEFO / Batch Expiry Alert | `stock_batches` | `idx_batch_expiry (tenant_id, company_id, expiry_date)` |
| HR Daily Attendance Dashboard | `attendance_logs` | `uq_att_emp_date (tenant_id, company_id, employee_id, attendance_date)` + `(tenant_id, company_id, attendance_date, status)` |
| Production Overdue & Action Center | `production_orders`, `production_exceptions` | `idx_prod_status (tenant_id, company_id, status, planned_end)` / `idx_pexc_status` |
| Audit Trail Lookup | `audit_logs` | `idx_audit_entity (tenant_id, entity_type, entity_id)` + `idx_audit_tenant_time (tenant_id, created_at)` |

---

## 3. Slow Query Governance

- Enable `slow_query_log = ON` with `long_query_time = 0.5` in Staging and Production.
- Every PR introducing a new reporting or list query must include `EXPLAIN FORMAT=JSON` verification confirming no `ALL` (full table scan) on transactional tables > 10,000 rows.
