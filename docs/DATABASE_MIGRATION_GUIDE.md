# RSR TECH ERP — Database Migration Guide (Alembic + MySQL 8.4)

**Document Owner:** Agent 11 (Database Architect) & Agent 15 (DevOps Engineer)  
**Tooling:** SQLAlchemy 2.x + Alembic + MySQL 8.4 LTS (`pymysql` / `aiomysql` or `mysqlclient`)

---

## 1. Dual Migration Tracks

Because Platform Control (`rsr_platform_db`) and Tenant Data (`rsr_erp_*`) are separate schemas, Alembic maintains two independent version directories:
- `backend/alembic_platform/` -> Targets `rsr_platform_db`
- `backend/alembic_tenant/` -> Targets `rsr_erp_shared` AND iterates across every active `DEDICATED_DB` / `DEDICATED_INSTANCE` tenant route via a controlled migration runner (`python -m app.cli.migrate_tenants`).

---

## 2. Zero-Downtime Expand-and-Contract Policy

Production MySQL 8.4 migrations must avoid locking active transactional tables:
1. **Expand:** Add new nullable columns, new tables, or new indexes using `ALGORITHM=INPLACE, LOCK=NONE` where supported by InnoDB.
2. **Backfill:** Run batched Python/SQL backfill jobs (1,000–5,000 rows per transaction) with throttling.
3. **Switch:** Deploy application code reading/writing the new structure.
4. **Contract:** In a subsequent release after validation, drop deprecated columns/tables.

---

## 3. Mandatory Migration Review & Rollback Gate

Before any migration merges to `main`:
1. **Database Architect Approval:** Agent 11 reviews generated SQL (`alembic upgrade head --sql`) for MySQL 8.4 compatibility, `DECIMAL(18,4)` precision, `tenant_id` prefixes, and foreign key integrity.
2. **Up & Down Verification:** CI runs `alembic upgrade head`, seeds realistic fixture data, runs `alembic downgrade -1`, and re-runs `alembic upgrade head`.
3. **Backup Before Production Apply:** Automated pre-migration MySQL snapshot taken before running production migrations; rollback plan documented in the PR.
