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


---

## Release 1.0.0-rc1 (Months 2–12 Complete Implementation — Pre-Production QA Gate)
**Date:** 2026-12-14  
**Classification:** **Testing / Release Candidate** (NOT yet declared `Production Ready` until live MySQL 8.4 integration, load, security pen-test, and backup/restore drills execute and pass per PART 22)

### Complete Implemented Scope
- **All 12 Enterprise Modules (M01–M12):** Organisation, HR & Payroll, Finance & Accounting, Inventory & Warehouse, Sales, Procurement, Manufacturing, Projects, CRM, Administration/RBAC/Approvals/Integrations, Global Executive BI & CSV Export, and Platform Console (SaaS).
- **All 6 Integrated End-to-End Workflows (Workflows A–F):** Lead-to-Revenue, Procure-to-Pay (3-Way Matching), Inventory Transfer, Manufacturing (MRP + Action Center), Employee Payroll -> GL, and Project Management -> Profitability.
- **Clients & Operations:** React + TypeScript + Tailwind Web App, React Native Android & iOS App, Docker/Nginx Production Stack, GitHub Actions MySQL 8.4 CI, and Backup/Restore scripts.
- **Release 1 Scope Compliance:** Zero AI Agents or AI-powered dashboards included in Release 1; exclusive MySQL 8.4 LTS persistent database architecture maintained throughout.
