# RSR TECH ERP — Multi-Tenant Isolation Design

**Document Owner:** Agent 11 (Database Architect), Agent 12 (Security Engineer), Agent 01 (CTO)  
**Version:** 1.0.0-foundation  
**Status:** Under Review

---

## 1. Supported Multi-Tenancy Deployment Models

RSR TECH ERP supports three isolation tiers using **MySQL 8.4 LTS** exclusively, selected per tenant in the Platform Control Database (`platform_db.tenants.isolation_mode`):

| Tier | Mode | Target Customer | Architecture |
|---|---|---|---|
| **Tier 1 (Default)** | `SHARED_DB` | SMB & Mid-Market SaaS | Shared MySQL 8.4 database with mandatory `tenant_id` column on every tenant-scoped table and enforced query filtering |
| **Tier 2** | `DEDICATED_DB` | Regulated / High-Volume Enterprise | Separate MySQL 8.4 schema/database (`erp_tenant_<slug>`) on shared MySQL cluster, routed dynamically by `TenantSessionRouter` |
| **Tier 3** | `DEDICATED_INSTANCE` | Global Enterprise / Private Cloud / On-Prem | Separate MySQL 8.4 server instance (encrypted connection DSN in Platform Control DB) |

---

## 2. Control Plane vs. Data Plane Separation

- **Platform Control Database (`rsr_platform_db`):** Stores `tenants`, `tenant_db_routes`, `subscription_plans`, `tenant_subscriptions`, `addon_pricing`, `demo_requests`, `platform_users`, `platform_audit_logs`, `global_currencies`, and `platform_integrations`.
- **Tenant Data Plane (`rsr_erp_shared` or `rsr_erp_t_<id>`):** Stores all operational ERP & CRM tables (`organisations`, `companies`, `employees`, `journal_entries`, `stock_ledger_entries`, `sales_orders`, etc.).
- Even in `DEDICATED_DB` and `DEDICATED_INSTANCE` modes, `tenant_id` remains present on every table to keep schemas 100% identical across all three tiers and allow seamless tenant migration between tiers.

---

## 3. Four-Layer Tenant Isolation Enforcement

```mermaid
flowchart LR
    REQ["HTTP Request"] --> L1["Layer 1: Tenant Resolution Middleware<br/>(Subdomain / JWT claim / API Key)"]
    L1 --> L2["Layer 2: ContextVar + DB Router<br/>(Selects MySQL Pool & sets current_tenant_id)"]
    L2 --> L3["Layer 3: SQLAlchemy ORM Interceptor<br/>(Auto-injects WHERE tenant_id = :tid & stamps INSERTs)"]
    L3 --> L4["Layer 4: Composite Foreign Keys & Unique Constraints<br/>(tenant_id included in PK/UK/FKs)"]
```

1. **Layer 1 — Request Resolution:** Tenant identity is extracted from the verified JWT `tid` claim (never blindly trusted from mutable query parameters or unverified headers). Subdomain/host resolution is used strictly for pre-auth login/branding lookup.
2. **Layer 2 — Request Context & DB Routing:** Python `contextvars.ContextVar` binds `TenantContext(tenant_id, company_id, isolation_mode)` for the request lifecycle and Celery task context. `TenantSessionRouter` acquires a MySQL connection from the tenant's pool.
3. **Layer 3 — Mandatory ORM Query Guard:** A SQLAlchemy `do_orm_execute` event listener automatically appends `WHERE tenant_id = :current_tenant_id` to every `SELECT`, `UPDATE`, and `DELETE` against any `TenantMixin` model. Queries without a bound `TenantContext` **fail closed** (raise `TenantContextMissingError`) unless explicitly marked `@platform_scoped`.
4. **Layer 4 — Database Structural Guard:** All natural unique keys (e.g., `sku`, `invoice_number`, `employee_code`, `email` within tenant) are composite unique constraints prefixed with `tenant_id` (and `company_id` where company-scoped). Foreign keys enforce tenant alignment.

---

## 4. Platform Admin Privileged Access Policy

- Platform Administrators do **not** have default query access to tenant business tables.
- Support impersonation/inspection requires:
  1. Explicit tenant opt-in grant (`support_access_grants` with expiry <= 4 hours) OR documented break-glass ticket reference.
  2. MFA re-verification by the Platform Admin.
  3. Read-only default mode; every action logged to both `platform_audit_logs` and the tenant's `audit_logs`.

---

## 5. Automated Isolation Verification

Every CI pipeline executes a dedicated **Cross-Tenant Isolation Test Suite** (`tests/security/test_tenant_isolation.py`):
- Seeds Tenant A and Tenant B with full ERP/CRM records.
- Attempts direct ID guessing (`GET /api/v1/sales/orders/{tenant_b_id}`), bulk update, export, search, report aggregation, and document download using Tenant A's token.
- Asserts `404 Not Found` or empty results (never `403` leaking resource existence, and never Tenant B data).
