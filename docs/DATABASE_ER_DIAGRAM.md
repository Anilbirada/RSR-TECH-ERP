# RSR TECH ERP — Database Entity Relationship Diagrams

**Document Owner:** Agent 11 (Database Architect)  
**Database Engine:** MySQL 8.4 LTS (InnoDB)

---

## 1. Platform SaaS & Organisation Core

```mermaid
erDiagram
    TENANTS ||--o{ TENANT_SUBSCRIPTIONS : subscribes
    SUBSCRIPTION_PLANS ||--o{ TENANT_SUBSCRIPTIONS : defines
    TENANTS ||--o{ TENANT_DB_ROUTES : routes
    TENANTS ||--o{ ORGANISATIONS : owns
    ORGANISATIONS ||--o{ COMPANIES : contains
    COMPANIES ||--o{ BRANCHES : operates
    COMPANIES ||--o{ BUSINESS_UNITS : segments
    COMPANIES ||--o{ DEPARTMENTS : structures
    COMPANIES ||--o{ FISCAL_YEARS : defines
    FISCAL_YEARS ||--o{ FINANCIAL_PERIODS : divides
    USERS ||--o{ USER_ROLES : assigned
    ROLES ||--o{ USER_ROLES : grants
    ROLES ||--o{ ROLE_PERMISSIONS : contains
    PERMISSIONS ||--o{ ROLE_PERMISSIONS : mapped
```

---

## 2. Finance & Double-Entry Accounting

```mermaid
erDiagram
    COMPANIES ||--o{ ACCOUNTS : owns
    ACCOUNTS ||--o{ ACCOUNTS : parent_of
    COMPANIES ||--o{ COST_CENTRES : tracks
    COMPANIES ||--o{ PROFIT_CENTRES : tracks
    FINANCIAL_PERIODS ||--o{ JOURNAL_ENTRIES : contains
    JOURNAL_ENTRIES ||--|{ JOURNAL_ENTRY_LINES : balances
    ACCOUNTS ||--o{ JOURNAL_ENTRY_LINES : posted_to
    COMPANIES ||--o{ BANK_ACCOUNTS : holds
    BANK_ACCOUNTS ||--o{ BANK_RECONCILIATIONS : reconciles
    COMPANIES ||--o{ FIXED_ASSETS : owns
    FIXED_ASSETS ||--o{ FIXED_ASSET_DEPRECIATION : depreciates
    COMPANIES ||--o{ BUDGETS : plans
    BUDGETS ||--|{ BUDGET_LINES : allocates
```

---

## 3. Inventory, Sales, CRM & Procurement

```mermaid
erDiagram
    PRODUCTS ||--o{ PRODUCT_VARIANTS : has
    WAREHOUSES ||--o{ WAREHOUSE_LOCATIONS : contains
    PRODUCTS ||--o{ STOCK_BALANCES : stocked_as
    WAREHOUSES ||--o{ STOCK_BALANCES : stores
    PRODUCTS ||--o{ STOCK_LEDGER_ENTRIES : audited_by
    PRODUCTS ||--o{ STOCK_RESERVATIONS : reserved_in

    CRM_LEADS ||--o| CUSTOMERS : converts_to
    CUSTOMERS ||--o{ CRM_OPPORTUNITIES : has
    CUSTOMERS ||--o{ SALES_QUOTATIONS : receives
    CUSTOMERS ||--o{ SALES_ORDERS : places
    SALES_ORDERS ||--|{ SALES_ORDER_LINES : contains
    SALES_ORDERS ||--o{ DELIVERY_NOTES : fulfilled_by
    SALES_ORDERS ||--o{ SALES_INVOICES : billed_by
    SALES_INVOICES ||--o{ PAYMENT_ALLOCATIONS : settled_by

    SUPPLIERS ||--o{ PURCHASE_ORDERS : receives
    PURCHASE_ORDERS ||--|{ PURCHASE_ORDER_LINES : contains
    PURCHASE_ORDERS ||--o{ GOODS_RECEIPT_NOTES : received_via
    PURCHASE_ORDERS ||--o{ VENDOR_INVOICES : matched_against
    VENDOR_INVOICES ||--o{ VENDOR_PAYMENTS : paid_by
```

---

## 4. Manufacturing, HR/Payroll & Projects

```mermaid
erDiagram
    PRODUCTS ||--o{ BILLS_OF_MATERIAL : defined_by
    BILLS_OF_MATERIAL ||--|{ BOM_LINES : requires
    BILLS_OF_MATERIAL ||--o{ PRODUCTION_ORDERS : executes
    WORK_CENTRES ||--o{ WORK_ORDER_OPERATIONS : runs
    PRODUCTION_ORDERS ||--o{ WORK_ORDER_OPERATIONS : steps
    PRODUCTION_ORDERS ||--o{ QUALITY_INSPECTIONS : inspected_by
    PRODUCTION_ORDERS ||--o{ PRODUCTION_EXCEPTIONS : alerts

    EMPLOYEES ||--o{ ATTENDANCE_LOGS : clocks
    EMPLOYEES ||--o{ LEAVE_APPLICATIONS : requests
    EMPLOYEES ||--o{ PAYSLIPS : paid_via
    PAYROLL_RUNS ||--|{ PAYSLIPS : generates

    PROJECTS ||--o{ PROJECT_MILESTONES : tracks
    PROJECTS ||--o{ PROJECT_TASKS : schedules
    PROJECTS ||--o{ TIMESHEETS : logs_hours
    PROJECTS ||--o{ PROJECT_EXPENSES : incurs
    PROJECTS ||--o{ PROJECT_DEFECTS : resolves
```
