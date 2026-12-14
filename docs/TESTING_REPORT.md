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

*No application code has been generated yet (Month 1 Architecture Gate). Executed test counts and CI evidence will be recorded here starting Month 2 — zero fabricated results.*
