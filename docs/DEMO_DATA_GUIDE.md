# RSR TECH ERP — 3-Industry Demo Data & Reset Guide

**Script:** `backend/app/cli/seed_demo_industries.py`  
**Safety Policy:** Demo data is strictly deterministic, idempotent (safe to re-run without duplicates), and isolated to local development / explicitly enabled demo tenants. Never run against production customer databases.

---

## Included Demo Companies

1. **Aarav Retail Mart (`RET-AARAV`) — Retail Business**
   - 3 Warehouses (`WH-RET-MAIN`, `WH-RET-NORTH`, `WH-RET-SOUTH`)
   - 10+ Retail Products with SKUs, purchase cost, selling price, and reorder levels + Opening Stock
   - 5 Suppliers, 10 Customers, 5 Employees
   - Chart of Accounts + Opening Balanced Journal Entry

2. **Nova Precision Manufacturing (`MFG-NOVA`) — Manufacturing Business**
   - 3 Warehouses (`WH-NOVA-RM`, `WH-NOVA-WIP`, `WH-NOVA-FG`)
   - Raw Materials (`RM-STEEL`, `RM-MOTOR`, `RM-FRAME`, `RM-PCB`, `RM-BOLT`) + Finished Products (`FG-LATHE-X1`, `FG-PRESS-P2`)
   - Work Centres (`WC-CNC-01`, `WC-ASSY-01`), Multi-Component BOM, Planned Production Order & Opening Raw Material Stock

3. **BrightPath Professional Services (`SRV-BRIGHT`) — Service Business**
   - Customers, CRM Leads & Opportunities, Employees
   - Active Client Projects (`PRJ-ERP-IMPL`, `PRJ-CLOUD-MIG`) with Tasks & Budgets
   - Chart of Accounts & Service Revenue Ledger

## Running the Idempotent Demo Seeder

```powershell
cd "e:\anil erp\backend"
.\.venv\Scripts\python.exe -m app.cli.seed_demo_industries
```
