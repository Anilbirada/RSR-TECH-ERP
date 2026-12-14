# RSR TECH ERP — Known Issues, Open Gaps & Technical Debt

**Document Owner:** Agent 02 (Product Manager) & Agent 13 (QA Automation Engineer)  
**Last Updated:** 2026-12-14

---

| ID | Severity | Category | Description | Status | Mitigation / Action Required |
|---|---|---|---|---|---|
| **KI-001** | Medium | Discovery / Reference | The 28-page **Mossie ERP reference PDF** cited in the Master Prompt was not present in `e:\anil erp` or attached to the initial prompt. | Open | Baseline mapping completed from Master Prompt specifications in [REFERENCE_ANALYSIS.md](REFERENCE_ANALYSIS.md). Place PDF in `docs/references/` or attach it for a page-by-page field/screen reconciliation pass. |
| **KI-002** | Low | Dev Environment | Local Windows PowerShell has script execution policy restricting `npm.ps1` (`UnauthorizedAccess`), and `mysql` CLI is not installed natively on PATH (Docker 29.9.3, Python 3.12.10, and Node 26.7.0 are available). | Open | Use `npm.cmd` in PowerShell (or configure user execution policy) and run **MySQL 8.4 LTS** via Docker Compose (`mysql:8.4`) in Month 2. |
