# RSR TECH ERP — API Standards & Reference Architecture

**Document Owner:** Agent 09 (Backend Lead) & Agent 16 (Documentation Engineer)  
**Framework:** FastAPI (Python 3.12+) with Pydantic v2 & OpenAPI 3.1  
**Version:** 1.0.0-foundation  

---

## 1. URL Naming & Versioning Conventions

- **Base Path:** `/api/v1` (URI major versioning; breaking changes require `/api/v2`, additive fields stay backward-compatible).
- **Realm Separation:**
  - Tenant ERP & CRM APIs: `/api/v1/{module}/{plural-kebab-resource}`
    - Examples: `/api/v1/finance/journal-entries`, `/api/v1/inventory/stock-transfers`, `/api/v1/procurement/purchase-orders`, `/api/v1/hr/payroll-runs`
  - Platform SaaS Console APIs: `/api/v1/platform/{plural-kebab-resource}`
    - Examples: `/api/v1/platform/tenants`, `/api/v1/platform/subscription-plans`, `/api/v1/platform/demo-requests`
  - Public Endpoints: `/api/v1/public/demo-requests`, `/api/v1/auth/login`
- **State-Transition Actions:** Express business workflow actions explicitly as sub-resources via `POST`:
  - `POST /api/v1/finance/journal-entries/{id}/post`
  - `POST /api/v1/finance/journal-entries/{id}/reverse`
  - `POST /api/v1/sales/orders/{id}/confirm`
  - `POST /api/v1/procurement/vendor-invoices/{id}/match`

---

## 2. Standard Request Headers

| Header | Required | Purpose |
|---|---|---|
| `Authorization` | Protected routes | `Bearer <access_jwt>` |
| `X-Company-Id` | Company-scoped routes | Active company ID selected via Company Switcher (validated against user's authorised companies) |
| `Idempotency-Key` | Financial/Stock/Payment POSTs | UUID preventing duplicate postings/payments on retries (cached 24h) |
| `X-Request-Id` | Optional (auto-generated) | End-to-end correlation ID returned in response & audit logs |

---

## 3. Standard Response Envelope

### Single Resource (`200 OK` / `201 Created`)
```json
{
  "success": true,
  "data": { "id": 1042, "order_number": "SO-2026-0001", "grand_total": "14500.0000" },
  "meta": { "request_id": "a7f3c9d2-...", "timestamp_utc": "2026-12-14T13:20:00Z" }
}
```
> Note: Monetary and quantity `DECIMAL` values are serialised as **strings** (e.g., `"14500.0000"`) to eliminate IEEE-754 floating-point precision loss in JavaScript/JSON clients.

### Paginated Collection (`200 OK`)
```json
{
  "success": true,
  "data": [ ... ],
  "pagination": {
    "page": 1,
    "page_size": 25,
    "total_items": 312,
    "total_pages": 13,
    "has_next": true
  },
  "meta": { "request_id": "a7f3c9d2-..." }
}
```

### Standard Error Response (`4xx` / `5xx`)
```json
{
  "success": false,
  "error": {
    "code": "FINANCE_PERIOD_CLOSED",
    "message": "Posting date 2026-03-31 falls within a closed financial period.",
    "details": [{ "field": "posting_date", "reason": "Period FY25-P12 is CLOSED" }]
  },
  "meta": { "request_id": "a7f3c9d2-..." }
}
```

---

## 4. Filtering, Sorting & Search Query Standard

Every collection `GET` endpoint supports a uniform query contract:
- **Pagination:** `?page=1&page_size=25` (max `100`; cursor pagination available for high-volume ledgers).
- **Sorting:** `?sort=-created_at,order_number` (`-` prefix = descending, validated against allow-listed sortable columns).
- **Search:** `?search=acme` (searches designated indexed text fields).
- **Structured Filters:** `?status=POSTED&branch_id=4&date_from=2026-01-01&date_to=2026-12-31`.
- **Export:** `?export=csv|xlsx|pdf` (queues async Celery export for > 5,000 rows and returns job ID).

---

## 5. HTTP Status Code Semantics

- `200 OK` — Successful read, update, or synchronous action.
- `201 Created` — Resource created.
- `202 Accepted` — Long-running job queued (MRP run, large export, bulk import).
- `400 Bad Request` — Malformed syntax.
- `401 Unauthorized` — Missing, expired, or invalid token.
- `403 Forbidden` — Authenticated user lacks RBAC permission or company scope.
- `404 Not Found` — Resource does not exist (or belongs to another tenant — never leak existence).
- `409 Conflict` — Optimistic lock version mismatch, duplicate unique key, or invalid workflow state transition.
- `422 Unprocessable Entity` — Pydantic validation or business-rule failure (e.g., unbalanced journal, negative stock).
- `429 Too Many Requests` — Rate limit exceeded.

---

## 6. Module Endpoint Blueprint (Release 1)

| Module | Base Prefix | Core Resources |
|---|---|---|
| Auth & Session | `/api/v1/auth` | `login`, `refresh`, `logout`, `mfa/*`, `me`, `navigation` |
| Organisation | `/api/v1/org` | `organisations`, `companies`, `branches`, `business-units`, `departments`, `fiscal-years`, `financial-periods` |
| Administration | `/api/v1/admin` | `users`, `roles`, `permissions`, `approval-policies`, `approval-requests`, `documents`, `audit-logs`, `custom-fields` |
| Finance | `/api/v1/finance` | `accounts`, `cost-centres`, `journal-entries`, `bank-accounts`, `reconciliations`, `fixed-assets`, `budgets`, `reports/*` |
| Inventory | `/api/v1/inventory` | `products`, `variants`, `categories`, `uoms`, `warehouses`, `stock-balances`, `stock-ledger`, `transfers`, `adjustments`, `mrp` |
| Sales | `/api/v1/sales` | `price-lists`, `quotations`, `orders`, `deliveries`, `invoices`, `payments`, `returns`, `credit-notes` |
| Procurement | `/api/v1/procurement` | `suppliers`, `purchase-requests`, `rfqs`, `purchase-orders`, `grns`, `vendor-invoices`, `vendor-payments` |
| Manufacturing | `/api/v1/manufacturing` | `work-centres`, `boms`, `production-orders`, `work-orders`, `quality-inspections`, `maintenance`, `exceptions` |
| HR & Payroll | `/api/v1/hr` | `employees`, `attendance`, `leaves`, `shifts`, `salary-structures`, `payroll-runs`, `payslips`, `recruitment`, `okrs` |
| Projects | `/api/v1/projects` | `projects`, `milestones`, `tasks`, `timesheets`, `expenses`, `defects`, `profitability` |
| CRM | `/api/v1/crm` | `leads`, `customers`, `contacts`, `opportunities`, `campaigns`, `tickets` |
| BI & Reporting | `/api/v1/reports` | `executive-dashboard`, `module-dashboards/*`, `exports` |
| Platform Console | `/api/v1/platform` | `dashboard`, `demo-requests`, `tenants`, `plans`, `addons`, `subscriptions`, `billing`, `integrations`, `audit-logs` |
