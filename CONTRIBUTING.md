# Contributing to RSR TECH ERP

Thank you for contributing to RSR TECH ERP! Please follow these engineering governance standards:

1. **MySQL 8.4 LTS Only:** All persistent application data must remain in MySQL 8.4 LTS using `DECIMAL(18,4)` for monetary amounts and UTC timestamps. Never introduce alternative persistent databases (SQLite, PostgreSQL, MongoDB).
2. **Backend-Enforced Security:** Never rely on frontend-only checks. Every protected endpoint must enforce authentication, tenant isolation, company access, and RBAC permissions in FastAPI.
3. **Zero Secrets in Git:** Never commit `.env`, API keys, private keys, database dumps, or third-party binaries. Always update `.env.example` with safe placeholder values.
4. **Testing & Build Gate:** Before opening a PR, run `pytest -q` in `backend/` and `npm run build` in `frontend/` and ensure zero failures.
5. **Clean Branches:** Develop on feature branches (`feat/...`, `fix/...`) and avoid force-pushing shared history.
