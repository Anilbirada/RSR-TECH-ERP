# RSR TECH ERP — Deployment Guide

**Document Owner:** Agent 15 (DevOps Engineer)  
**Version:** 1.0.0-foundation  
**Supported Topologies:** Local Docker Compose, Cloud SaaS (AWS/Azure/Kubernetes), Private Cloud, On-Premise Docker

---

## 1. Containerised Stack (`infra/docker-compose.yml` — Planned Month 2)

| Service | Image / Runtime | Responsibility |
|---|---|---|
| `mysql` | `mysql:8.4` (LTS) | Exclusive persistent database (`rsr_platform_db` + `rsr_erp_shared`), InnoDB tuned, binlog enabled |
| `redis` | `redis:7-alpine` | Ephemeral Celery broker & non-authoritative cache only |
| `backend` | Python 3.12 + FastAPI + Gunicorn/Uvicorn | Stateless modular monolith REST/WebSocket API |
| `celery_worker` | Python 3.12 + Celery | Async exports, emails, webhooks, MRP runs, payroll PDFs |
| `celery_beat` | Python 3.12 + Celery Beat | Scheduled reports, subscription renewal checks, outbox relay |
| `frontend` | Node 22 build -> Nginx Alpine | Static React + TypeScript SPA (Tenant App + Platform Console) |
| `nginx` | `nginx:1.27-alpine` | TLS 1.3 termination, reverse proxy, rate limiting, security headers |

---

## 2. Environment Configuration & Secrets

- All runtime configuration injected via environment variables (never hardcoded).
- Production secrets (`MYSQL_PASSWORD`, `JWT_PRIVATE_KEY`, `APP_MASTER_KEY`, `SMTP_PASSWORD`) stored in AWS Secrets Manager / Azure Key Vault / HashiCorp Vault or encrypted Kubernetes Secrets.
- Strict separation between `dev`, `staging`, and `production` MySQL instances.

---

## 3. CI/CD Pipeline Architecture (GitHub Actions / GitLab CI)

1. **Pull Request Gate:**
   - Backend: `ruff` lint, `mypy` type check, `pytest` unit + MySQL 8.4 integration + tenant-isolation tests.
   - Frontend: `eslint`, `tsc --noEmit`, `vitest`, production Vite build check.
   - Security: Dependency vulnerability scan (`pip-audit`, `npm audit`), secret scanning (`gitleaks`).
2. **Staging Deploy (on merge to `develop`/`main`):**
   - Build & push immutable Docker images tagged with Git SHA.
   - Run pre-migration snapshot -> `alembic upgrade head` (platform + tenants) -> rolling deploy -> Playwright E2E smoke suite.
3. **Production Release (tagged release + CTO/QA sign-off):**
   - Automated MySQL backup -> zero-downtime migration -> canary/blue-green rollout -> healthcheck (`/health/live`, `/health/ready`) -> monitoring verification.
