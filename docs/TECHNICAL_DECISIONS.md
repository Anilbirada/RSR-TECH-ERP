# RSR TECH ERP — Technical Decisions (ADR Log)

**Document Owner:** Agent 01 (CTO)  
**Version:** 1.0.0-foundation  

---

## ADR-001: MySQL 8.4 LTS as Exclusive Persistent Database
- **Status:** Accepted (Non-Negotiable)
- **Context:** Enterprise ERP requires ACID transactions, strict referential integrity, predictable locking, and a single standardised relational engine.
- **Decision:** Use **MySQL 8.4 LTS (InnoDB)** exclusively for all persistent application data. Use `DECIMAL(18,4)` for monetary/quantity fields and `DATETIME(6)` (UTC) for timestamps. Redis is permitted strictly for ephemeral Celery queues and non-authoritative caching.
- **Consequences:** All SQL, migrations (Alembic), and queries must use MySQL 8.4-compatible syntax (`utf8mb4_0900_ai_ci`, InnoDB row-level locking).

## ADR-002: Modular Monolith Over Early Microservices
- **Status:** Accepted
- **Context:** ERP workflows (Order-to-Cash, Procure-to-Pay, Manufacturing) span multiple modules and require strict ACID consistency (e.g., stock ledger + GL posting in one transaction).
- **Decision:** Build a FastAPI Modular Monolith with strict module service boundaries (`app/modules/*`) and zero cross-module direct table writes.
- **Consequences:** Single ACID transaction scope across modules, simpler CI/CD and on-premise deployment, with clean interfaces if a high-load domain (e.g., Reporting or Integrations) is extracted later.

## ADR-003: Three-Tier Multi-Tenancy with Unified Schema
- **Status:** Accepted
- **Context:** Global SaaS SMBs need cost-efficient shared hosting while large enterprises require database-per-tenant or dedicated MySQL instances.
- **Decision:** Separate `rsr_platform_db` (control plane) from tenant data planes. Include `tenant_id` on every tenant table across all three tiers (`SHARED_DB`, `DEDICATED_DB`, `DEDICATED_INSTANCE`) enforced via SQLAlchemy query interceptors and composite keys.
- **Consequences:** Identical Alembic migrations across all tiers and frictionless tenant tier upgrades.

## ADR-004: Immutable Financial & Inventory Ledgers
- **Status:** Accepted
- **Context:** Regulatory compliance and auditability prohibit silent deletion or mutation of posted accounting journals or stock movements.
- **Decision:** Posted `journal_entries` and `stock_ledger_entries` are append-only. Corrections are executed exclusively via linked reversal/adjustment entries.
- **Consequences:** 100% reproducible Trial Balance, Balance Sheet, and Stock Valuation at any historical timestamp.

## ADR-005: Exclusion of AI Agents & AI Dashboards from Release 1
- **Status:** Accepted
- **Context:** Release 1 must achieve rock-solid enterprise ERP/CRM operational accuracy without non-deterministic AI features destabilising core workflows.
- **Decision:** Exclude AI Agents and AI-generated dashboard insights from Release 1; deliver deterministic BI dashboards and structured REST APIs/event outbox so AI capabilities can plug in safely in Release 2+.

## ADR-006: Transactional Outbox Pattern for Async Integrations & Events
- **Status:** Accepted
- **Context:** Redis is ephemeral; publishing Celery jobs directly after DB commit risks lost emails/webhooks on crashes.
- **Decision:** Write outbound async events to MySQL `outbox_events` inside the same business transaction; a lightweight relay dispatches them to Celery/Redis with idempotent consumers.
