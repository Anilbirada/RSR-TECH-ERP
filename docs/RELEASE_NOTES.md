# RSR TECH ERP — Release Notes

## Release 0.1.0-foundation (Month 1 — Architecture & Engineering Foundation Gate)
**Date:** 2026-12-14  
**Classification:** Architecture Baseline (Pre-Implementation — Not Production Ready)

### Highlights
- Established the complete enterprise architectural blueprint for **RSR TECH ERP** across all 12 modules, 6 integrated end-to-end workflows (Workflows A–F), and separate Tenant ERP + Platform SaaS Console planes.
- Finalised the **MySQL 8.4 LTS (InnoDB)** exclusive database design with `DECIMAL(18,4)` financial precision, immutable double-entry GL & stock ledger models, and three-tier multi-tenant isolation (`SHARED_DB`, `DEDICATED_DB`, `DEDICATED_INSTANCE`).
- Defined the `/api/v1` REST contract standard, granular hierarchical RBAC security architecture, premium white + gradient UI/UX design system, 12-month phased backlog, and QA acceptance gates.
- Confirmed Release 1 scope exclusion of AI Agents and AI-powered dashboards.

### Next Milestone
- **CTO Architecture Review Sign-Off** -> Proceed to **Month 2 (Platform Foundation)**: Docker Compose (MySQL 8.4 + Redis + FastAPI + React), Auth/MFA, Multi-Tenant Router, Organisation Management (M01), Administration & RBAC (M10), and App Shell with Company Switcher.
