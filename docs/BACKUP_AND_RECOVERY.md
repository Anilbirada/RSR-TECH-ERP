# RSR TECH ERP — Backup & Disaster Recovery Plan

**Document Owner:** Agent 15 (DevOps Engineer) & Agent 11 (Database Architect)  
**Database Engine:** MySQL 8.4 LTS (InnoDB)

---

## 1. Recovery Objectives

| Metric | Target |
|---|---|
| **RPO (Recovery Point Objective)** | <= 15 minutes (via continuous MySQL binary log archiving) |
| **RTO (Recovery Time Objective)** | <= 2 hours for full SaaS platform restoration |
| **Retention Policy** | Daily snapshots (30 days), Weekly snapshots (12 weeks), Monthly statutory archives (7 years) |

---

## 2. MySQL 8.4 Backup Strategy

1. **Daily Full Physical/Logical Backup:** Automated encrypted backup using Percona XtraBackup or `mysqldump --single-transaction --routines --triggers --master-data=2` covering `rsr_platform_db` and all tenant schemas.
2. **Continuous Binlog Archiving (PITR):** MySQL `binlog_format = ROW` archived every 5–15 minutes to immutable, cross-region, AES-256 encrypted object storage (S3 Object Lock / Azure Immutable Blob).
3. **Document Storage Replication:** Cross-region replication for uploaded invoices, employee documents, and payslips.

---

## 3. Automated Restore Verification & DR Drills

- **Monthly Automated Restore Test:** A CI/scheduled job restores the latest encrypted backup + binlogs into an isolated ephemeral MySQL 8.4 container and runs integrity checks:
  - Row counts & checksum verification.
  - Trial Balance equilibrium check (`SUM(debit) == SUM(credit)`).
  - Stock balance vs. Stock ledger reconciliation check.
- **Quarterly Full DR Simulation:** End-to-end failover rehearsal documented with actual measured RTO/RPO in the ops log.
