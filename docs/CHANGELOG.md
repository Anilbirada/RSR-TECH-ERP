# Changelog

All notable changes to **RSR TECH ERP** are documented in this file following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and Semantic Versioning.

## [0.2.0-month2] - 2026-12-14
### Added
- **Infrastructure (`infra/`):** Docker Compose stack for **MySQL 8.4 LTS** (InnoDB, utf8mb4, binlog ROW) and **Redis 7**, database init script (`rsr_platform_db`, `rsr_erp_shared`, test schemas), and `.env.example`.
- **Backend (`backend/`):** FastAPI modular monolith with 4-layer multi-tenant isolation (`TenantContext` + SQLAlchemy ORM query guard + insert stamping), Argon2id password hashing, JWT realm separation (`tenant` vs `platform`), rotating refresh tokens with reuse-family revocation, TOTP MFA, immutable audit logging, M01 Organisation APIs, M10 Administration & RBAC APIs, M12 Platform Console bootstrap APIs, MySQL 8.4 seed CLI, and `pytest` unit + MySQL 8.4 isolation test suites.
- **Frontend (`frontend/`):** React 18 + TypeScript + Tailwind CSS white-background + gradient enterprise UI shell with collapsible 12-module sidebar, live Company Switcher (`X-Company-Id`), Light/Dark theme toggle, Tenant & Platform Login, Organisation Management, Administration & RBAC, and Platform Console screens.

## [0.1.0-foundation] - 2026-12-14
### Added
- Initialized Git repository on `main` branch with `.gitignore` and root `README.md`.
- Completed Month 1 Foundation & Architecture documentation suite (PART 20 Tasks 1–10):
  - Product & Business Discovery (`PRODUCT_REQUIREMENTS.md`, `BUSINESS_REQUIREMENTS.md`, `REFERENCE_ANALYSIS.md`).
  - System, Security, Multi-Tenant Isolation, Module Dependency Map, and ADR Log (`SYSTEM_ARCHITECTURE.md`, `SECURITY_ARCHITECTURE.md`, `TENANT_ISOLATION_DESIGN.md`, `MODULE_DEPENDENCY_MAP.md`, `TECHNICAL_DECISIONS.md`).
  - MySQL 8.4 LTS Database Architecture, ER Diagrams, executable DDL (`DATABASE_SCHEMA.sql`), Index Strategy, and Migration Guide.
  - REST API Standards (`API_DOCUMENTATION.md`) and Premium UI/UX Design System (`UI_UX_GUIDELINES.md`).
  - 12-Month Development Roadmap, Module Status Tracker, QA & Testing Plan, Deployment Guide, Backup & Recovery Plan, Known Issues, and Release Notes.
