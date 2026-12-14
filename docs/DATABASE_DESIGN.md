# RSR TECH ERP — MySQL 8.4 LTS Database Design

**Document Owner:** Agent 11 (Database Architect) & Agent 01 (CTO)  
**Database Engine:** **MySQL 8.4 LTS (InnoDB — Exclusive Persistent Database)**  
**Character Set / Collation:** `utf8mb4` / `utf8mb4_0900_ai_ci`  
**Version:** 1.0.0-foundation  

---

## 1. Non-Negotiable Database Standards

1. **MySQL 8.4 LTS Only:** No PostgreSQL, SQLite, MongoDB, SQL Server, or Oracle. All SQL and Alembic migrations target MySQL 8.4 InnoDB exclusively.
2. **Primary Keys:** `BIGINT UNSIGNED AUTO_INCREMENT` for high-throughput internal relational joins, paired with optional `CHAR(36)` `public_id` (UUIDv7/v4) where external API opacity is required.
3. **Financial & Quantity Precision:**
   - Monetary amounts: `DECIMAL(18,4)` — **never** `FLOAT` or `DOUBLE`.
   - Exchange rates: `DECIMAL(18,8)`.
   - Inventory quantities: `DECIMAL(18,4)`.
   - Percentages / tax rates: `DECIMAL(7,4)`.
4. **Timestamps & Timezones:** All temporal columns use `DATETIME(6)` stored strictly in **UTC**; timezone display conversion happens at the presentation/API layer using the company/user timezone setting.
5. **Optimistic Locking:** Mutable master and transactional headers include `version INT UNSIGNED NOT NULL DEFAULT 1` to prevent lost concurrent updates.
6. **Soft Delete vs. Immutability:**
   - Master data (`customers`, `suppliers`, `products`, `employees`) supports `is_active` / `deleted_at` (soft archive, never physical delete if referenced).
   - Posted financial journals (`journal_entries`, `journal_entry_lines`), `stock_ledger_entries`, and `audit_logs` are **strictly immutable** (append-only; corrections require reversal/adjustment rows).

---

## 2. Logical Database Separation

| Schema Name | Purpose | Contents |
|---|---|---|
| `rsr_platform_db` | Platform Control Plane | Tenants, DB routing metadata, subscription plans, add-ons, tenant subscriptions, billing transactions, demo requests, platform users, currencies, platform audit logs |
| `rsr_erp_shared` | Default Shared Tenant Data Plane | All 11 operational ERP/CRM modules with mandatory `tenant_id` on every table |
| `rsr_erp_t_<slug>` | Dedicated Tenant Data Plane (Tier 2/3) | Identical DDL to `rsr_erp_shared` hosted in an isolated MySQL schema or dedicated MySQL 8.4 instance |

---

## 3. Financial Data Integrity Model

- **Balanced Journal Rule:** `journal_entries` stores `total_debit`, `total_credit`, and `status` (`DRAFT`, `POSTED`, `REVERSED`). Before transitioning to `POSTED`:
  1. The service verifies `financial_periods.status = 'OPEN'` for `posting_date`.
  2. Verifies `SUM(debit_base) == SUM(credit_base)` and `SUM(debit_base) > 0` across `journal_entry_lines`.
  3. Acquires a per-company sequential voucher lock to assign gapless `entry_number`.
  4. Sets `posted_at = UTC_TIMESTAMP(6)` and `posted_by`.
- **Reversal Chain:** Reversing a posted journal creates a new journal with `reversed_entry_id = original.id`, swapped debits/credits, and updates `original.status = 'REVERSED'` (never mutating amounts or lines).
- **Sub-Ledger Reconciliation:** Every posted Customer Invoice, Vendor Bill, Payment, Stock Movement, Payroll Run, and Depreciation Run stores `journal_entry_id` referencing its GL entry.

---

## 4. Inventory Consistency Model

- **Append-Only Stock Ledger:** Every receipt, issue, transfer, production consumption, finished goods receipt, and adjustment appends to `stock_ledger_entries` with `qty_change`, `unit_cost`, `value_change`, `running_qty`, and `running_value`.
- **Materialised Balance with Row Locking:** `stock_balances` maintains `(tenant_id, company_id, warehouse_id, location_id, product_id, variant_id, batch_id)` with `qty_on_hand` and `qty_reserved`. Stock issues acquire `SELECT ... FOR UPDATE` on the balance row, enforce `qty_on_hand - qty_reserved >= requested_qty` (when `companies.allow_negative_stock = 0`), update `stock_balances`, and insert into `stock_ledger_entries` within one InnoDB transaction.

---

## 5. Complete DDL Reference

The complete, executable MySQL 8.4 LTS DDL covering all 12 modules is maintained in [DATABASE_SCHEMA.sql](DATABASE_SCHEMA.sql). Visual entity relationships are documented in [DATABASE_ER_DIAGRAM.md](DATABASE_ER_DIAGRAM.md).
