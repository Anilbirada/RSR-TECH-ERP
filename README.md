# RSR TECH ERP

**Enterprise ERP + CRM + Multi-Tenant SaaS Business Management Platform**

RSR TECH ERP is an original, unified enterprise resource planning and customer relationship management platform built on a modular monolith architecture with **Python (FastAPI)**, **React (TypeScript + Tailwind CSS)**, **React Native (Android & iOS)**, and **MySQL 8.4 LTS** as the exclusive persistent database.

---

## Project Phase

- **Current Phase:** Month 1 — Product Discovery, Architecture & Foundation (PART 20)
- **Release 1 Scope:** Complete ERP, CRM, Finance, Inventory, Procurement, Sales, HR & Payroll, Manufacturing, Projects, Executive Reporting, Enterprise Security, Integrations, and Platform Console (SaaS).
- **Explicit Release 1 Exclusion:** AI Agents and AI-powered executive dashboards are excluded from Release 1 to guarantee core operational and financial stability; architecture remains extensible for future AI capabilities.

---

## Repository Structure (Planned & Active)

```text
e:\anil erp/
├── docs/                           # Enterprise architecture, requirements, DB, API, UI/UX, QA & Ops docs
│   ├── PRODUCT_REQUIREMENTS.md
│   ├── BUSINESS_REQUIREMENTS.md
│   ├── REFERENCE_ANALYSIS.md
│   ├── SYSTEM_ARCHITECTURE.md
│   ├── SECURITY_ARCHITECTURE.md
│   ├── TENANT_ISOLATION_DESIGN.md
│   ├── MODULE_DEPENDENCY_MAP.md
│   ├── DATABASE_DESIGN.md
│   ├── DATABASE_ER_DIAGRAM.md
│   ├── DATABASE_SCHEMA.sql
│   ├── DATABASE_INDEX_STRATEGY.md
│   ├── DATABASE_MIGRATION_GUIDE.md
│   ├── API_DOCUMENTATION.md
│   ├── UI_UX_GUIDELINES.md
│   ├── DEVELOPMENT_ROADMAP.md
│   ├── MODULE_STATUS.md
│   ├── TESTING_REPORT.md
│   ├── DEPLOYMENT_GUIDE.md
│   ├── BACKUP_AND_RECOVERY.md
│   ├── TECHNICAL_DECISIONS.md
│   ├── KNOWN_ISSUES.md
│   ├── CHANGELOG.md
│   └── RELEASE_NOTES.md
├── backend/                        # (Month 2+) FastAPI modular monolith + SQLAlchemy + Alembic
├── frontend/                       # (Month 2+) React + TypeScript + Tailwind CSS web application
├── mobile/                         # (Month 10+) React Native Android & iOS applications
└── infra/                          # (Month 2+) Docker, Docker Compose, Nginx, CI/CD, observability
```

---

## Documentation Index

### 1. Product & Business Discovery
- [PRODUCT_REQUIREMENTS.md](docs/PRODUCT_REQUIREMENTS.md) — Product vision, 12 modules, personas, requirements traceability matrix
- [BUSINESS_REQUIREMENTS.md](docs/BUSINESS_REQUIREMENTS.md) — Industry workflows, business rules, end-to-end Workflows A–F
- [REFERENCE_ANALYSIS.md](docs/REFERENCE_ANALYSIS.md) — Mapping of Mossie ERP reference capabilities and enterprise gap analysis

### 2. Architecture & Security
- [SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md) — Modular monolith, backend, frontend, mobile, integration, and deployment architecture
- [SECURITY_ARCHITECTURE.md](docs/SECURITY_ARCHITECTURE.md) — Auth, MFA, RBAC hierarchy, encryption, OWASP controls, audit logging
- [TENANT_ISOLATION_DESIGN.md](docs/TENANT_ISOLATION_DESIGN.md) — Shared-DB, DB-per-tenant, and dedicated-instance isolation models
- [MODULE_DEPENDENCY_MAP.md](docs/MODULE_DEPENDENCY_MAP.md) — Cross-module contracts, domain events, and transaction boundaries
- [TECHNICAL_DECISIONS.md](docs/TECHNICAL_DECISIONS.md) — Architecture Decision Records (ADRs)

### 3. MySQL 8.4 LTS Database
- [DATABASE_DESIGN.md](docs/DATABASE_DESIGN.md) — Relational model, financial integrity rules, UTC & DECIMAL precision
- [DATABASE_ER_DIAGRAM.md](docs/DATABASE_ER_DIAGRAM.md) — Mermaid ER diagrams across all 12 domains
- [DATABASE_SCHEMA.sql](docs/DATABASE_SCHEMA.sql) — Executable MySQL 8.4 LTS InnoDB DDL schema
- [DATABASE_INDEX_STRATEGY.md](docs/DATABASE_INDEX_STRATEGY.md) — Tenant-prefixed composite indexes, covering indexes, query patterns
- [DATABASE_MIGRATION_GUIDE.md](docs/DATABASE_MIGRATION_GUIDE.md) — Alembic workflow, zero-downtime migrations, rollback policy

### 4. API & UI/UX Standards
- [API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md) — REST conventions, `/api/v1` versioning, pagination, filtering, error schema
- [UI_UX_GUIDELINES.md](docs/UI_UX_GUIDELINES.md) — RSR TECH ERP visual identity, white + gradient design system, navigation, components

### 5. Planning, Quality & Operations
- [DEVELOPMENT_ROADMAP.md](docs/DEVELOPMENT_ROADMAP.md) — 12-month phased backlog, milestones, and acceptance criteria
- [MODULE_STATUS.md](docs/MODULE_STATUS.md) — Live status tracker across all modules
- [TESTING_REPORT.md](docs/TESTING_REPORT.md) — QA strategy, test scenarios, edge-case matrix, acceptance gates
- [DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md) — Docker, Nginx, cloud/on-prem deployment, CI/CD
- [BACKUP_AND_RECOVERY.md](docs/BACKUP_AND_RECOVERY.md) — MySQL backup automation, PITR, RPO/RTO, DR drills
- [KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md) — Open gaps, technical debt, and environment notes
- [CHANGELOG.md](docs/CHANGELOG.md) — Versioned change log
- [RELEASE_NOTES.md](docs/RELEASE_NOTES.md) — Release notes log
