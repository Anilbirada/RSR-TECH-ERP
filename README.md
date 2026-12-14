# RSR TECH ERP

**Enterprise Power. Simple Experience. One Connected Business Platform.**

RSR TECH ERP is a full-stack, multi-tenant Enterprise ERP + CRM + SaaS Business Management Platform built on a modular monolith architecture using **Python (FastAPI)**, **React (TypeScript + Tailwind CSS)**, **React Native (Android & iOS)**, and **MySQL 8.4 LTS** as the exclusive persistent application database.

---

## Core Capabilities

- **12 Integrated Business Modules:** Organisation Management, Finance & Accounting (Double-Entry GL, P&L, Balance Sheet, Fixed Assets), Inventory & Warehouse (Stock Ledger, MRP Shortages), Procurement (Suppliers, POs, GRNs, 3-Way Match), Sales Management (O2C), CRM (Leads, Opportunities, Customers, Support Tickets), HR & Payroll, Manufacturing (8-Stage `MFG FLOW`, BOMs, Action Center), Project Management, Administration & RBAC, Executive BI & Reporting, and Platform SaaS Console.
- **Three-Level Adaptive UX:** Switch seamlessly between **Beginner**, **Professional**, and **Enterprise** modes without overriding backend RBAC permissions.
- **Universal Business Search (`Ctrl+K`):** Permission-aware live search across products, warehouses, customers, suppliers, orders, invoices, employees, leads, and projects.
- **Unified Work & Approval Centre + Visual Workflow Builder:** Central approval inbox and multi-stage no-code approval policy builder.
- **11 Configurable Industry Templates & CSV Import Centre:** Pre-configured blueprints for Manufacturing, Retail, Wholesale, Distribution, Construction, IT Services, Healthcare, Education, Hospitality, Logistics, and Professional Services, plus dry-run validated CSV imports.
- **Release 1 Scope:** Complete traditional ERP + CRM operations with zero AI agents or fabricated analytics.

---

## Technology Stack

| Layer | Technology |
|---|---|
| **Backend** | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Argon2, PyJWT |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, TanStack Query, Zustand, Lucide Icons |
| **Database** | **MySQL 8.4 LTS ONLY** (InnoDB, `utf8mb4`, `DECIMAL(18,4)`, strict FK & check constraints) |
| **Cache / Queue** | Redis (ephemeral cache & background task coordination only) |
| **Mobile** | React Native (Android & iOS) sharing `/api/v1` |
| **Infrastructure** | Docker, Docker Compose, Nginx, GitHub Actions CI |

---

## Repository Structure

```text
RSR-TECH-ERP/
├── backend/                # FastAPI modular monolith, SQLAlchemy models, CLI seeders, pytest suite
├── frontend/               # React + TypeScript + Tailwind CSS web application
├── mobile/                 # React Native (Android & iOS) mobile client
├── infra/                  # Docker Compose (dev & prod), Nginx reverse proxy, MySQL init & backup scripts
├── docs/                   # Architecture, ER diagrams, schema SQL, API specs, QA & deployment guides
├── .github/workflows/      # CI pipeline
├── .env.example            # Safe environment variable template
└── README.md
```

---

## Prerequisites

- **MySQL 8.4 LTS** (or Docker Desktop)
- **Python 3.12+**
- **Node.js 20+** and `npm`

---

## Local Development Setup

### 1. Environment Configuration
Copy `.env.example` to `.env` and set strong local credentials (never commit `.env`):

```bash
cp .env.example .env
```

### 2. MySQL 8.4 LTS Database Setup
Create the platform and shared tenant databases (`rsr_platform_db`, `rsr_erp_shared`) and grant access to your configured `MYSQL_USER`, or start the stack via Docker Compose:

```bash
docker compose -f infra/docker-compose.yml up -d mysql redis
```

### 3. Backend Setup & Migrations
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

### 4. Seed Base & 8-Month Demo Data (Development / Demo Only)
> **Security Note:** Never run demo seeders against production customer databases.

```bash
python -m app.cli.seed
python -m app.cli.seed_demo_industries
```

This idempotently creates 8 months (`2026-05` to `2026-12`) of balanced historical transactions across **RSR-US**, **Aarav Retail Mart (Retail)**, **Nova Precision Manufacturing (Manufacturing)**, and **BrightPath Professional Services (Services)**.

### 5. Run Backend API
```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
- Interactive OpenAPI Docs: `http://127.0.0.1:8000/api/v1/docs`
- Health Check: `http://127.0.0.1:8000/health/ready`

### 6. Run Frontend Web Application
```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```
- Web App URL: `http://127.0.0.1:5173`

---

## Testing & Verification

```bash
# Backend automated test suite
cd backend
pytest -q

# Frontend TypeScript type-check & production bundle
cd frontend
npm run build
```

---

## Production Docker Deployment

```bash
docker compose -f infra/docker-compose.prod.yml up -d --build
```
In production (`APP_ENV=production`), `backend/app/core/config.py` enforces strong `JWT_SECRET_KEY`, `APP_ENCRYPTION_KEY`, and non-default `MYSQL_PASSWORD` values at startup.

---

## Documentation Index

- [SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md) · [DATABASE_DESIGN.md](docs/DATABASE_DESIGN.md) · [DATABASE_SCHEMA.sql](docs/DATABASE_SCHEMA.sql)
- [SECURITY_ARCHITECTURE.md](docs/SECURITY_ARCHITECTURE.md) · [TENANT_ISOLATION_DESIGN.md](docs/TENANT_ISOLATION_DESIGN.md)
- [API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md) · [UI_UX_GUIDELINES.md](docs/UI_UX_GUIDELINES.md)
- [PDF_FEATURE_ANALYSIS.md](docs/PDF_FEATURE_ANALYSIS.md) · [COMPETITIVE_ANALYSIS_AND_DIFFERENTIATION.md](docs/COMPETITIVE_ANALYSIS_AND_DIFFERENTIATION.md)
- [MODULE_COMPLETION_MATRIX.md](docs/MODULE_COMPLETION_MATRIX.md) · [DEMO_DATA_GUIDE.md](docs/DEMO_DATA_GUIDE.md)
- [DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md) · [BACKUP_AND_RECOVERY.md](docs/BACKUP_AND_RECOVERY.md) · [TESTING_REPORT.md](docs/TESTING_REPORT.md)
