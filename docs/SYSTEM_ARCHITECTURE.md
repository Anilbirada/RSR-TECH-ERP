# RSR TECH ERP — System Architecture

**Document Owner:** Agent 01 (CTO), Agent 07 (Frontend Lead), Agent 09 (Backend Lead), Agent 15 (DevOps Engineer)  
**Version:** 1.0.0-foundation  
**Status:** Under Review

---

## 1. Architectural Pattern: Modular Monolith

RSR TECH ERP begins as a **strictly bounded Modular Monolith** deployed as cohesive backend and frontend artifacts, avoiding premature microservices while preserving clean extraction boundaries for future scale.

```mermaid
flowchart TB
    subgraph Clients["Client Layer"]
        WEB["Tenant Web App (React + TS + Tailwind)"]
        CONSOLE["Platform Console (React + TS + Tailwind)"]
        MOBILE["Mobile App (React Native — Android & iOS)"]
        EXT["External Webhooks / Biometric / Barcode / APIs"]
    end

    subgraph Edge["Edge & Gateway Layer"]
        NGINX["Nginx Reverse Proxy / TLS 1.3 / Rate Limiting"]
    end

    subgraph App["FastAPI Modular Monolith (Python 3.12+)"]
        MW["Middleware: Request ID, Tenant Resolver, JWT Auth, RBAC, Audit"]
        subgraph Modules["Bounded Business Domain Modules"]
            M1["Org & Admin"]
            M2["HR & Payroll"]
            M3["Finance & Accounting"]
            M4["Inventory & Warehouse"]
            M5["Sales & CRM"]
            M6["Procurement"]
            M7["Manufacturing & QC"]
            M8["Projects"]
            M9["BI & Reporting"]
            M10["Platform SaaS"]
        end
        CORE["Shared Kernel: PostingService, ApprovalEngine, DocumentService, EventBus"]
    end

    subgraph Async["Background Workers"]
        CELERY["Celery Workers + Beat Scheduler"]
        REDIS["Redis (Ephemeral Queue & Cache ONLY)"]
    end

    subgraph Data["Persistent Storage (Authoritative)"]
        MYSQL["MySQL 8.4 LTS (InnoDB — Exclusive Persistent DB)"]
        OBJ["S3-Compatible Object Storage (Encrypted Documents / Payslips / Exports)"]
    end

    WEB & CONSOLE & MOBILE & EXT --> NGINX
    NGINX --> MW
    MW --> Modules
    Modules --> CORE
    CORE --> MYSQL
    CORE --> OBJ
    CORE --> REDIS
    REDIS --> CELERY
    CELERY --> MYSQL
    CELERY --> OBJ
```

---

## 2. Backend Architecture (Python + FastAPI)

### Directory & Module Boundaries (`backend/`)
```text
backend/
├── app/
│   ├── main.py                     # FastAPI factory, lifespan, middleware registration
│   ├── core/                       # Config, DB session router, security, exceptions, logging
│   ├── shared/                     # BaseModel, TenantMixin, CompanyMixin, Pagination, Audit, ApprovalEngine
│   ├── modules/
│   │   ├── platform_console/       # M12: Tenants, plans, billing, demo requests, global integrations
│   │   ├── organisation/           # M01: Orgs, companies, branches, BUs, depts, fiscal periods
│   │   ├── administration/         # M10: Users, RBAC, custom fields, workflows, documents, audit
│   │   ├── finance/                # M03: COA, GL, Journals, AR, AP, Banking, Fixed Assets, Budgets
│   │   ├── inventory/              # M04: Products, variants, warehouses, stock ledger, batches, serials, MRP
│   │   ├── procurement/            # M06: Suppliers, PR, RFQ, PO, GRN, 3-way match, bills, payments
│   │   ├── sales/                  # M05: Quotes, price lists, SO, deliveries, invoices, returns
│   │   ├── crm/                    # M09: Leads, customers, opportunities, campaigns, tickets
│   │   ├── hr_payroll/             # M02: Employees, attendance, leaves, shifts, payroll, ATS, OKRs
│   │   ├── manufacturing/          # M07: Work centres, BOMs, routings, work orders, WIP, QC, maintenance
│   │   ├── projects/               # M08: Projects, milestones, tasks, timesheets, expenses, defects
│   │   └── reporting/              # M11: Executive KPIs, module dashboards, PDF/Excel/CSV export engine
│   ├── integrations/               # SMTP, WhatsApp, Payment Gateways, GST/E-Invoice, Meta Ads, Telephony
│   └── workers/                    # Celery tasks (exports, payroll batch, MRP run, webhooks, emails)
├── alembic/                        # MySQL 8.4 migrations
└── tests/                          # Unit, integration, API, tenant-isolation, workflow E2E tests
```

### Module Communication Rules
1. **No Cross-Module Direct Table Writes:** Module A never executes `INSERT`/`UPDATE` directly on Module B's tables. It invokes Module B's public **Domain Service Interface** (e.g., `FinancePostingService.post_journal(...)`, `InventoryService.reserve_stock(...)`).
2. **Atomic Transactional Consistency:** Synchronous cross-module operations (e.g., Delivery Note -> Stock Issue + COGS Journal) execute within a single MySQL `InnoDB` ACID transaction (`Session` passed through Unit of Work).
3. **Async Side Effects:** Emails, WhatsApp alerts, webhook dispatches, large PDF/Excel exports, and scheduled reports run via Celery + Redis using transactional outbox records stored in MySQL (`outbox_events`) so no event is lost if Redis restarts.

---

## 3. Frontend Architecture (React + TypeScript + Tailwind CSS)

- **Build Tool:** Vite + TypeScript (strict mode).
- **Routing:** React Router v7 with route-level code splitting (`React.lazy`) per module and separate route trees for `/app/*` (Tenant ERP) and `/platform/*` (Platform Console).
- **Server State:** TanStack Query (caching, background refetch, optimistic invalidation, query keys scoped by `[tenantId, companyId, ...]`).
- **Client UI State:** Zustand (sidebar collapse state, active company switcher, theme light/dark, global search modal).
- **Forms & Validation:** React Hook Form + Zod schemas mirrored from backend OpenAPI contracts.
- **Tables & Charts:** TanStack Table v8 (server-side pagination, sorting, column visibility, bulk actions, export) + Recharts/ECharts for interactive drill-down charts.
- **Design System:** Unified component library under `frontend/src/components/ui/` implementing [UI_UX_GUIDELINES.md](UI_UX_GUIDELINES.md).

---

## 4. Mobile Architecture (React Native — Android & iOS)

- **Framework:** React Native (TypeScript) targeting Android and iOS from a single codebase.
- **API Consumption:** Consumes the exact same `/api/v1/*` FastAPI endpoints with device-bound refresh tokens stored in OS Keychain / Android Keystore.
- **Offline Policy:** Offline caching and queued mutations are enabled **strictly** for permitted field workflows: Attendance clock-in/out (with GPS/timestamp + server reconciliation), Leave draft requests, and CRM activity notes. Financial posting, inventory stock movements, and payroll approvals strictly require online server confirmation.
- **Conflict Resolution:** Optimistic concurrency via `version` / `updated_at` checks; conflicting offline edits surface a clear resolution prompt rather than silently overwriting server state.

---

## 5. Integration & Notification Architecture

- **Credential Vault:** Third-party API keys (SMTP, WhatsApp Business API, Payment Gateways, GST/E-Invoice, Meta Lead Ads, Telephony) are stored encrypted (AES-256-GCM envelope encryption) in MySQL (`integration_configs`), never exposed to frontend bundles or logs.
- **Outbound Webhooks:** Signed with HMAC-SHA256, dispatched asynchronously via Celery with exponential backoff, delivery logs (`webhook_deliveries`), and dead-letter inspection.
- **Inbound Webhooks & Devices:** Dedicated authenticated/signature-verified endpoints for Meta Lead Ads, Payment Gateway callbacks, Biometric attendance sync, and Barcode scanner inputs.

---

## 6. Deployment Architecture

- **Environments:** `local` (Docker Compose), `staging` (CI/CD mirror), `production` (SaaS cloud AWS/Azure or On-Premise Docker/Kubernetes).
- **Topology:** Nginx (TLS termination, static SPA assets, rate limiting) -> Stateless FastAPI containers (Uvicorn/Gunicorn) -> MySQL 8.4 LTS Primary + Read Replica (for heavy BI/reporting queries) + Redis (queue/cache) + Celery workers + Object Storage.
- **Observability:** Structured JSON logs (with `correlation_id`, `tenant_id`, `user_id`), Prometheus metrics, OpenTelemetry tracing, and centralised alerting.
