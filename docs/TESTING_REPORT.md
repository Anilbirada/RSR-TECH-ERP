# RSR TECH ERP — Quality Assurance & Testing Plan / Report

**Document Owner:** Agent 13 (QA Automation Engineer) & Agent 14 (Performance Engineer)  
**Version:** 1.0.0-foundation  
**Execution Status:** Test Plan Authored (Automated Execution begins in Month 2 upon codebase scaffolding)

---

## 1. Testing Pyramid & Tooling

| Test Layer | Tooling | Scope & Enforcement |
|---|---|---|
| **Unit Tests** | `pytest` (Backend), `Vitest` (Frontend) | Domain logic, tax/payroll/depreciation math, BOM explosion, Pydantic schemas |
| **Database & Migration Tests** | `pytest` + Testcontainers **MySQL 8.4 LTS** | Alembic up/down, CHECK constraints, foreign keys, `DECIMAL(18,4)` precision, row locking |
| **API & Integration Tests** | `pytest` + `httpx.AsyncClient` | FastAPI routes, RBAC 401/403, company scoping, idempotency keys, error contracts |
| **Multi-Tenant Isolation Tests** | Dedicated Security Suite | Cross-tenant read/write/export/search attempts across `SHARED_DB` and `DEDICATED_DB` |
| **End-to-End Workflow Tests** | `Playwright` (Web) + API E2E | Workflows A–F (Lead-to-Revenue, P2P, Transfer, Mfg, Payroll, Projects) |
| **Performance & Load Tests** | `Locust` / `k6` | Concurrent stock issues, concurrent journal posting, executive dashboard under 500+ virtual users |
| **Mobile Tests** | `Jest` + `Detox` | Auth, ESS attendance/leave, approvals, offline queue conflict resolution |

---

## 2. Mandatory Critical Test Scenarios

### 2.1 Financial Accuracy & Double-Entry Integrity
- **TC-FIN-01:** Attempt to post an unbalanced journal (`debit != credit`) -> Rejected with `422` and DB `CHECK` constraint safeguard.
- **TC-FIN-02:** Attempt to `PUT`/`DELETE` a `POSTED` journal -> Rejected (`409`); reversal creates linked mirror entry and Trial Balance nets to zero.
- **TC-FIN-03:** Attempt to post into a `CLOSED` financial period -> Rejected (`422 FINANCE_PERIOD_CLOSED`).
- **TC-FIN-04:** Verify multi-currency invoice + payment with FX rate change posts exact realised FX gain/loss to `DECIMAL(18,4)`.

### 2.2 Inventory Consistency & Concurrency
- **TC-INV-01:** Two concurrent Delivery Notes attempt to issue 8 units each when only 10 units exist (`allow_negative_stock = 0`) -> Exactly one succeeds, one fails cleanly with `422 INSUFFICIENT_STOCK`; balance never goes negative.
- **TC-INV-02:** Sum of all `stock_ledger_entries.qty_change` equals `stock_balances.qty_on_hand` across all warehouses and batches.
- **TC-INV-03:** FEFO picking selects earliest-expiring non-expired batch automatically.

### 2.3 Security, Permissions & Multi-Tenant Isolation
- **TC-SEC-01:** Tenant A user requests Tenant B's invoice/customer/employee by numeric ID -> Returns `404` (zero data leak).
- **TC-SEC-02:** Company 1 user sends `X-Company-Id: <Company 2>` without assignment -> Returns `403`.
- **TC-SEC-03:** Replaying a rotated refresh token immediately revokes the entire session token family.
- **TC-SEC-04:** Tenant user calls `/api/v1/platform/tenants` -> Returns `403`.

### 2.4 Edge-Case & Resilience Matrix
- Duplicate payment / stock movement with same `Idempotency-Key` returns original response without double-posting.
- Partial sales order fulfilment and partial GRN receipt leave exact remaining open quantities.
- Three-way match variance between PO, GRN, and Vendor Bill flags `MATCH_EXCEPTION` and blocks auto-posting.
- Database transaction failure mid-workflow rolls back both Stock Ledger and Journal Entry atomically.

---

## 3. Executed Test Log

| Date (UTC) | Suite | Environment | Result | Notes |
|---|---|---|---|---|
| 2026-12-14 | `backend/tests/test_security_unit.py` | Python 3.12.10, pytest 8.3.4 | **5 Passed, 0 Failed (0.48s)** | Verified Argon2id hashing, JWT realm/tenant claims, TOTP MFA + envelope encryption, fail-closed `TenantContext`, and OpenAPI registration of all Month 2 routes. |
| 2026-12-14 | `frontend` (`tsc -b && vite build`) | Node v26.7.0, TypeScript 5.7, Vite 6.4 | **Passed** | Strict TypeScript compilation and Vite production bundle succeeded with 0 errors and 0 npm audit vulnerabilities. |
| 2026-12-14 | `backend/tests/test_month2_foundation.py` (MySQL 8.4 LTS Integration & Cross-Tenant Isolation) | Requires Docker `mysql:8.4` | **Pending Execution** | Docker Desktop engine was not running on host; SQLite fallback is strictly prohibited by PART 7. Start Docker Desktop -> `docker compose -f infra/docker-compose.yml up -d` -> run `pytest tests/test_month2_foundation.py -v`. |

| 2026-12-14 | `test_security_unit.py` + `test_finance_unit.py` | Python 3.12.10, pytest 8.3.4 | **11 Passed, 0 Failed (0.71s)** | Verified Month 2 auth/MFA/tenant guards + Month 3 double-entry `DECIMAL(18,4)` balancing, FX precision, straight-line & declining-balance depreciation, and Month 3 OpenAPI routes. |
| 2026-12-14 | `frontend` (`tsc -b && vite build`) — M03 Finance | Node v26.7.0, TypeScript 5.7, Vite 6.4 | **Passed (8.34s)** | Strict TypeScript & Vite production build succeeded with M03 FinancePage active and 0 errors. |
| 2026-12-14 | `test_finance_mysql.py` (MySQL 8.4 LTS) | Requires Docker `mysql:8.4` | **Pending Execution** | Covers COA seeding, balanced posting, `409 JOURNAL_IMMUTABLE`, linked reversals, Trial Balance/P&L/Balance Sheet equilibrium, and `422 FINANCE_PERIOD_CLOSED`. |
| 2026-12-14 | `test_security_unit.py` + `test_finance_unit.py` + `test_inventory_procurement_unit.py` | Python 3.12.10, pytest 8.3.4 | **15 Passed, 0 Failed (0.47s)** | Added Month 4 weighted-average valuation, negative-stock guard, 3-way matching engine (PO->GRN->Bill), and Month 4 OpenAPI route checks. |
| 2026-12-14 | `test_inventory_procurement_mysql.py` (Workflow B & C, MySQL 8.4) | Requires Docker `mysql:8.4` | **Pending Execution** | Full MySQL 8.4 E2E for PO -> GRN -> Stock Ledger + GL -> 3-Way Match Bill -> AP GL and Inter-Warehouse Transfer. |
| 2026-12-14 | `test_security_unit.py` + `test_finance_unit.py` + `test_inventory_procurement_unit.py` + `test_sales_crm_unit.py` | Python 3.12.10, pytest 8.3.4 | **18 Passed, 0 Failed (2.19s)** | Added Month 5 `DECIMAL(18,4)` order/tax math, customer credit-limit enforcement, and Month 5 CRM/Sales OpenAPI route verification. |
| 2026-12-14 | `test_sales_crm_mysql.py` (Workflow A: Lead to Revenue, MySQL 8.4) | Requires Docker `mysql:8.4` | **Pending Execution** | Full MySQL 8.4 E2E for Lead -> Customer -> SO -> Stock Reserve -> Delivery/COGS GL -> Invoice/AR/Revenue/Tax GL -> Payment Receipt -> P&L & Trial Balance check. |
| 2026-12-14 | `test_security_unit.py` .. `test_hr_payroll_unit.py` (Months 2–6) | Python 3.12.10, pytest 8.3.4 | **20 Passed, 0 Failed (0.66s)** | Added Month 6 `DECIMAL(18,4)` payroll calculation (base + allowances + 1.5x overtime - LOP - tax) and HR/Payroll OpenAPI route checks. |
| 2026-12-14 | `test_hr_payroll_mysql.py` (Workflow E: Hire-to-Pay, MySQL 8.4) | Requires Docker `mysql:8.4` | **Pending Execution** | Full MySQL 8.4 E2E for Employee -> Attendance/OT -> Approved LOP Leave -> Prepare Payroll -> Post to Finance GL -> Trial Balance equilibrium check. |
| 2026-12-14 | `test_security_unit.py` .. `test_mfg_projects_unit.py` (Months 2–7) | Python 3.12.10, pytest 8.3.4 | **23 Passed, 0 Failed (0.63s)** | Added Month 7 MRP scrap/shortage explosion, production yield %, project profitability/margin/budget burn, and Month 7 OpenAPI route checks. |
| 2026-12-14 | `test_mfg_projects_mysql.py` (Workflows D & F, MySQL 8.4) | Requires Docker `mysql:8.4` | **Pending Execution** | Full MySQL 8.4 E2E for BOM -> MO -> Release/Consume -> Complete/FG Receipt -> Yield and Project -> Timesheet -> Executive Project Dashboard. |
| 2026-12-14 | `test_security_unit.py` .. `test_reporting_workflows_unit.py` (Months 2–9) | Python 3.12.10, pytest 8.3.4 | **25 Passed, 0 Failed (0.59s)** | Added Month 8–9 CSV export formatting and OpenAPI route verification for Approval Engine, Encrypted Integrations, and Executive BI. |
| 2026-12-14 | `test_executive_dashboard_mysql.py` (MySQL 8.4) | Requires Docker `mysql:8.4` | **Pending Execution** | Verifies Approval Policy/Request transitions, secret-masked Integrations, real-DB Executive KPIs, and CSV streaming export. |
| 2026-12-14 | **FULL SUITE (`pytest -v` — all 34 tests)** | Oracle MySQL 8.0.44 InnoDB (`127.0.0.1:3306`), Python 3.12.10 | **34 Passed, 0 Failed (18.64s)** | All 25 unit tests + all 9 live MySQL integration tests passed: Auth/MFA/Refresh-Reuse, Cross-Tenant Isolation, Double-Entry GL Immutability/Reversal/Closed-Period, Workflows A–F, Approvals, Encrypted Integrations, and Executive BI + CSV Export. |
