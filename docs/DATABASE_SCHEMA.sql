-- ============================================================================
-- RSR TECH ERP — ENTERPRISE MYSQL 8.4 LTS SCHEMA (FOUNDATION BASELINE)
-- Engine: MySQL 8.4 LTS (InnoDB ONLY)
-- Charset: utf8mb4 / utf8mb4_0900_ai_ci
-- Precision: DECIMAL(18,4) for monetary & quantity values; UTC DATETIME(6)
-- ============================================================================

SET NAMES utf8mb4;
SET time_zone = '+00:00';

-- ============================================================================
-- SECTION A: PLATFORM CONTROL PLANE DATABASE (rsr_platform_db)
-- ============================================================================
CREATE DATABASE IF NOT EXISTS rsr_platform_db
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE rsr_platform_db;

CREATE TABLE currencies (
    code            CHAR(3) NOT NULL,
    name            VARCHAR(100) NOT NULL,
    symbol          VARCHAR(12) NOT NULL,
    decimal_places  TINYINT UNSIGNED NOT NULL DEFAULT 2,
    is_active       TINYINT(1) NOT NULL DEFAULT 1,
    PRIMARY KEY (code)
) ENGINE=InnoDB;

CREATE TABLE subscription_plans (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    code                VARCHAR(50) NOT NULL,
    name                VARCHAR(120) NOT NULL,
    billing_cycle       ENUM('MONTHLY','ANNUAL') NOT NULL DEFAULT 'MONTHLY',
    base_price          DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    currency_code       CHAR(3) NOT NULL DEFAULT 'USD',
    max_users           INT UNSIGNED NOT NULL DEFAULT 10,
    max_companies       INT UNSIGNED NOT NULL DEFAULT 1,
    max_storage_gb      INT UNSIGNED NOT NULL DEFAULT 10,
    included_modules    JSON NOT NULL,
    is_active           TINYINT(1) NOT NULL DEFAULT 1,
    created_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_plan_code (code),
    CONSTRAINT fk_plan_currency FOREIGN KEY (currency_code) REFERENCES currencies(code)
) ENGINE=InnoDB;

CREATE TABLE addon_pricing (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    code            VARCHAR(50) NOT NULL,
    name            VARCHAR(120) NOT NULL,
    unit_label      VARCHAR(50) NOT NULL,
    unit_price      DECIMAL(18,4) NOT NULL,
    currency_code   CHAR(3) NOT NULL DEFAULT 'USD',
    is_active       TINYINT(1) NOT NULL DEFAULT 1,
    PRIMARY KEY (id),
    UNIQUE KEY uq_addon_code (code),
    CONSTRAINT fk_addon_currency FOREIGN KEY (currency_code) REFERENCES currencies(code)
) ENGINE=InnoDB;

CREATE TABLE tenants (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    public_id           CHAR(36) NOT NULL,
    slug                VARCHAR(80) NOT NULL,
    name                VARCHAR(200) NOT NULL,
    industry_type       VARCHAR(80) NOT NULL DEFAULT 'GENERAL',
    status              ENUM('PENDING','TRIAL','ACTIVE','SUSPENDED','CANCELLED') NOT NULL DEFAULT 'TRIAL',
    isolation_mode      ENUM('SHARED_DB','DEDICATED_DB','DEDICATED_INSTANCE') NOT NULL DEFAULT 'SHARED_DB',
    primary_email       VARCHAR(255) NOT NULL,
    primary_phone       VARCHAR(40) NULL,
    country_code        CHAR(2) NOT NULL DEFAULT 'US',
    default_currency    CHAR(3) NOT NULL DEFAULT 'USD',
    trial_ends_at       DATETIME(6) NULL,
    created_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_tenant_public_id (public_id),
    UNIQUE KEY uq_tenant_slug (slug),
    KEY idx_tenant_status (status)
) ENGINE=InnoDB;

CREATE TABLE tenant_db_routes (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    db_schema_name      VARCHAR(128) NOT NULL,
    encrypted_dsn       VARBINARY(1024) NULL,
    is_active           TINYINT(1) NOT NULL DEFAULT 1,
    created_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_route_tenant (tenant_id),
    CONSTRAINT fk_route_tenant FOREIGN KEY (tenant_id) REFERENCES tenants(id)
) ENGINE=InnoDB;

CREATE TABLE tenant_subscriptions (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    plan_id             BIGINT UNSIGNED NOT NULL,
    status              ENUM('TRIAL','ACTIVE','PAST_DUE','CANCELLED','EXPIRED') NOT NULL,
    starts_at           DATETIME(6) NOT NULL,
    ends_at             DATETIME(6) NOT NULL,
    auto_renew          TINYINT(1) NOT NULL DEFAULT 1,
    custom_limits_json  JSON NULL,
    created_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    KEY idx_sub_tenant_status (tenant_id, status),
    CONSTRAINT fk_sub_tenant FOREIGN KEY (tenant_id) REFERENCES tenants(id),
    CONSTRAINT fk_sub_plan FOREIGN KEY (plan_id) REFERENCES subscription_plans(id)
) ENGINE=InnoDB;

CREATE TABLE subscription_transactions (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    subscription_id     BIGINT UNSIGNED NOT NULL,
    gateway_name        VARCHAR(50) NOT NULL,
    gateway_txn_ref     VARCHAR(150) NOT NULL,
    amount              DECIMAL(18,4) NOT NULL,
    currency_code       CHAR(3) NOT NULL,
    status              ENUM('PENDING','SUCCEEDED','FAILED','REFUNDED') NOT NULL,
    paid_at             DATETIME(6) NULL,
    created_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_gateway_ref (gateway_name, gateway_txn_ref),
    KEY idx_sub_txn_tenant (tenant_id, created_at),
    CONSTRAINT fk_subtxn_tenant FOREIGN KEY (tenant_id) REFERENCES tenants(id),
    CONSTRAINT fk_subtxn_sub FOREIGN KEY (subscription_id) REFERENCES tenant_subscriptions(id)
) ENGINE=InnoDB;

CREATE TABLE demo_requests (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    company_name        VARCHAR(200) NOT NULL,
    contact_name        VARCHAR(150) NOT NULL,
    email               VARCHAR(255) NOT NULL,
    phone               VARCHAR(40) NULL,
    industry            VARCHAR(80) NULL,
    employee_range      VARCHAR(40) NULL,
    status              ENUM('NEW','CONTACTED','SCHEDULED','CONVERTED','DISQUALIFIED') NOT NULL DEFAULT 'NEW',
    notes               TEXT NULL,
    created_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    KEY idx_demo_status (status, created_at)
) ENGINE=InnoDB;

CREATE TABLE platform_users (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    email               VARCHAR(255) NOT NULL,
    full_name           VARCHAR(150) NOT NULL,
    password_hash       VARCHAR(255) NOT NULL,
    mfa_secret_enc      VARBINARY(256) NULL,
    mfa_enabled         TINYINT(1) NOT NULL DEFAULT 0,
    role                ENUM('SUPER_ADMIN','BILLING_ADMIN','SUPPORT_ADMIN','AUDITOR') NOT NULL,
    is_active           TINYINT(1) NOT NULL DEFAULT 1,
    last_login_at       DATETIME(6) NULL,
    created_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_platform_email (email)
) ENGINE=InnoDB;

CREATE TABLE platform_integrations (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    provider_type       ENUM('SMTP','WHATSAPP','PAYMENT_GATEWAY','GST_EINVOICE','META_LEAD_ADS','TELEPHONY') NOT NULL,
    provider_name       VARCHAR(80) NOT NULL,
    config_json_enc     VARBINARY(4096) NOT NULL,
    is_active           TINYINT(1) NOT NULL DEFAULT 1,
    updated_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_platform_provider (provider_type, provider_name)
) ENGINE=InnoDB;

CREATE TABLE platform_audit_logs (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    platform_user_id    BIGINT UNSIGNED NULL,
    target_tenant_id    BIGINT UNSIGNED NULL,
    action              VARCHAR(100) NOT NULL,
    entity_type         VARCHAR(80) NOT NULL,
    entity_id           VARCHAR(64) NULL,
    details_json        JSON NULL,
    ip_address          VARCHAR(45) NULL,
    created_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    KEY idx_plat_audit_time (created_at),
    KEY idx_plat_audit_tenant (target_tenant_id, created_at)
) ENGINE=InnoDB;


-- ============================================================================
-- SECTION B: TENANT ERP & CRM DATA PLANE (rsr_erp_shared / rsr_erp_t_<slug>)
-- ============================================================================
CREATE DATABASE IF NOT EXISTS rsr_erp_shared
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE rsr_erp_shared;

-- ----------------------------------------------------------------------------
-- MODULE 01: ORGANISATION MANAGEMENT
-- ----------------------------------------------------------------------------
CREATE TABLE organisations (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    code            VARCHAR(50) NOT NULL,
    name            VARCHAR(200) NOT NULL,
    is_active       TINYINT(1) NOT NULL DEFAULT 1,
    created_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_org_code (tenant_id, code)
) ENGINE=InnoDB;

CREATE TABLE companies (
    id                      BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id               BIGINT UNSIGNED NOT NULL,
    organisation_id         BIGINT UNSIGNED NOT NULL,
    code                    VARCHAR(50) NOT NULL,
    legal_name              VARCHAR(220) NOT NULL,
    trade_name              VARCHAR(220) NULL,
    tax_registration_no     VARCHAR(64) NULL,
    base_currency           CHAR(3) NOT NULL DEFAULT 'USD',
    timezone                VARCHAR(64) NOT NULL DEFAULT 'UTC',
    allow_negative_stock    TINYINT(1) NOT NULL DEFAULT 0,
    inventory_valuation     ENUM('WEIGHTED_AVG','FIFO') NOT NULL DEFAULT 'WEIGHTED_AVG',
    settings_json           JSON NULL,
    is_active               TINYINT(1) NOT NULL DEFAULT 1,
    version                 INT UNSIGNED NOT NULL DEFAULT 1,
    created_at              DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at              DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_company_code (tenant_id, code),
    CONSTRAINT fk_comp_org FOREIGN KEY (organisation_id) REFERENCES organisations(id)
) ENGINE=InnoDB;

CREATE TABLE branches (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    code            VARCHAR(50) NOT NULL,
    name            VARCHAR(180) NOT NULL,
    address_json    JSON NULL,
    is_headquarters TINYINT(1) NOT NULL DEFAULT 0,
    is_active       TINYINT(1) NOT NULL DEFAULT 1,
    created_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_branch_code (tenant_id, company_id, code),
    CONSTRAINT fk_branch_company FOREIGN KEY (company_id) REFERENCES companies(id)
) ENGINE=InnoDB;

CREATE TABLE business_units (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    code            VARCHAR(50) NOT NULL,
    name            VARCHAR(160) NOT NULL,
    is_active       TINYINT(1) NOT NULL DEFAULT 1,
    PRIMARY KEY (id),
    UNIQUE KEY uq_bu_code (tenant_id, company_id, code),
    CONSTRAINT fk_bu_company FOREIGN KEY (company_id) REFERENCES companies(id)
) ENGINE=InnoDB;

CREATE TABLE departments (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    parent_id       BIGINT UNSIGNED NULL,
    code            VARCHAR(50) NOT NULL,
    name            VARCHAR(160) NOT NULL,
    is_active       TINYINT(1) NOT NULL DEFAULT 1,
    PRIMARY KEY (id),
    UNIQUE KEY uq_dept_code (tenant_id, company_id, code),
    CONSTRAINT fk_dept_company FOREIGN KEY (company_id) REFERENCES companies(id),
    CONSTRAINT fk_dept_parent FOREIGN KEY (parent_id) REFERENCES departments(id)
) ENGINE=InnoDB;

CREATE TABLE fiscal_years (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    name            VARCHAR(60) NOT NULL,
    start_date      DATE NOT NULL,
    end_date        DATE NOT NULL,
    status          ENUM('OPEN','CLOSED') NOT NULL DEFAULT 'OPEN',
    PRIMARY KEY (id),
    UNIQUE KEY uq_fy_name (tenant_id, company_id, name),
    CONSTRAINT fk_fy_company FOREIGN KEY (company_id) REFERENCES companies(id)
) ENGINE=InnoDB;

CREATE TABLE financial_periods (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    fiscal_year_id  BIGINT UNSIGNED NOT NULL,
    period_name     VARCHAR(40) NOT NULL,
    start_date      DATE NOT NULL,
    end_date        DATE NOT NULL,
    status          ENUM('OPEN','CLOSED','LOCKED') NOT NULL DEFAULT 'OPEN',
    closed_at       DATETIME(6) NULL,
    PRIMARY KEY (id),
    KEY idx_fp_company_dates (tenant_id, company_id, start_date, end_date),
    CONSTRAINT fk_fp_fy FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- MODULE 10: ADMINISTRATION, RBAC, APPROVALS, DOCUMENTS & AUDIT
-- ----------------------------------------------------------------------------
CREATE TABLE users (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    email               VARCHAR(255) NOT NULL,
    full_name           VARCHAR(160) NOT NULL,
    password_hash       VARCHAR(255) NOT NULL,
    mfa_secret_enc      VARBINARY(256) NULL,
    mfa_enabled         TINYINT(1) NOT NULL DEFAULT 0,
    email_verified_at   DATETIME(6) NULL,
    default_company_id  BIGINT UNSIGNED NULL,
    is_active           TINYINT(1) NOT NULL DEFAULT 1,
    failed_attempts     SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    locked_until        DATETIME(6) NULL,
    last_login_at       DATETIME(6) NULL,
    created_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_user_email (tenant_id, email)
) ENGINE=InnoDB;

CREATE TABLE roles (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    code            VARCHAR(64) NOT NULL,
    name            VARCHAR(120) NOT NULL,
    is_system       TINYINT(1) NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    UNIQUE KEY uq_role_code (tenant_id, code)
) ENGINE=InnoDB;

CREATE TABLE permissions (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    code            VARCHAR(120) NOT NULL,
    module_name     VARCHAR(60) NOT NULL,
    description     VARCHAR(255) NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_perm_code (code)
) ENGINE=InnoDB;

CREATE TABLE role_permissions (
    role_id         BIGINT UNSIGNED NOT NULL,
    permission_id   BIGINT UNSIGNED NOT NULL,
    PRIMARY KEY (role_id, permission_id),
    CONSTRAINT fk_rp_role FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE,
    CONSTRAINT fk_rp_perm FOREIGN KEY (permission_id) REFERENCES permissions(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE user_roles (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    user_id         BIGINT UNSIGNED NOT NULL,
    role_id         BIGINT UNSIGNED NOT NULL,
    scope_type      ENUM('TENANT','COMPANY','BRANCH','DEPARTMENT') NOT NULL DEFAULT 'COMPANY',
    company_id      BIGINT UNSIGNED NULL,
    branch_id       BIGINT UNSIGNED NULL,
    department_id   BIGINT UNSIGNED NULL,
    PRIMARY KEY (id),
    KEY idx_ur_user (tenant_id, user_id),
    CONSTRAINT fk_ur_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_ur_role FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE user_sessions (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    user_id             BIGINT UNSIGNED NOT NULL,
    token_family_id     CHAR(36) NOT NULL,
    refresh_token_hash  CHAR(64) NOT NULL,
    ip_address          VARCHAR(45) NULL,
    user_agent          VARCHAR(300) NULL,
    expires_at          DATETIME(6) NOT NULL,
    revoked_at          DATETIME(6) NULL,
    created_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_refresh_hash (refresh_token_hash),
    KEY idx_session_user (tenant_id, user_id, revoked_at),
    CONSTRAINT fk_sess_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE approval_policies (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    module_name     VARCHAR(60) NOT NULL,
    document_type   VARCHAR(60) NOT NULL,
    min_amount      DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    steps_json      JSON NOT NULL,
    is_active       TINYINT(1) NOT NULL DEFAULT 1,
    PRIMARY KEY (id),
    KEY idx_app_pol (tenant_id, company_id, document_type, is_active)
) ENGINE=InnoDB;

CREATE TABLE approval_requests (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    policy_id       BIGINT UNSIGNED NOT NULL,
    document_type   VARCHAR(60) NOT NULL,
    document_id     BIGINT UNSIGNED NOT NULL,
    current_step    TINYINT UNSIGNED NOT NULL DEFAULT 1,
    status          ENUM('PENDING','APPROVED','REJECTED','CANCELLED') NOT NULL DEFAULT 'PENDING',
    requested_by    BIGINT UNSIGNED NOT NULL,
    decided_by      BIGINT UNSIGNED NULL,
    decided_at      DATETIME(6) NULL,
    remarks         TEXT NULL,
    created_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    KEY idx_app_req_doc (tenant_id, company_id, document_type, document_id),
    KEY idx_app_req_status (tenant_id, company_id, status),
    CONSTRAINT fk_appreq_pol FOREIGN KEY (policy_id) REFERENCES approval_policies(id)
) ENGINE=InnoDB;

CREATE TABLE documents (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NULL,
    entity_type     VARCHAR(60) NOT NULL,
    entity_id       BIGINT UNSIGNED NOT NULL,
    category        VARCHAR(60) NOT NULL DEFAULT 'GENERAL',
    file_name       VARCHAR(255) NOT NULL,
    mime_type       VARCHAR(120) NOT NULL,
    file_size_bytes BIGINT UNSIGNED NOT NULL,
    storage_key     VARCHAR(512) NOT NULL,
    version_no      INT UNSIGNED NOT NULL DEFAULT 1,
    uploaded_by     BIGINT UNSIGNED NOT NULL,
    created_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    KEY idx_doc_entity (tenant_id, entity_type, entity_id)
) ENGINE=InnoDB;

CREATE TABLE audit_logs (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NULL,
    actor_user_id   BIGINT UNSIGNED NULL,
    actor_type      ENUM('TENANT_USER','PLATFORM_ADMIN','SYSTEM') NOT NULL DEFAULT 'TENANT_USER',
    module_name     VARCHAR(60) NOT NULL,
    entity_type     VARCHAR(80) NOT NULL,
    entity_id       VARCHAR(64) NOT NULL,
    action          VARCHAR(60) NOT NULL,
    before_json     JSON NULL,
    after_json      JSON NULL,
    ip_address      VARCHAR(45) NULL,
    request_id      CHAR(36) NULL,
    created_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    KEY idx_audit_tenant_time (tenant_id, created_at),
    KEY idx_audit_entity (tenant_id, entity_type, entity_id)
) ENGINE=InnoDB;

CREATE TABLE outbox_events (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    event_type      VARCHAR(100) NOT NULL,
    payload_json    JSON NOT NULL,
    status          ENUM('PENDING','PUBLISHED','FAILED') NOT NULL DEFAULT 'PENDING',
    retry_count     TINYINT UNSIGNED NOT NULL DEFAULT 0,
    created_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    published_at    DATETIME(6) NULL,
    PRIMARY KEY (id),
    KEY idx_outbox_status (status, created_at)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- MODULE 03: FINANCE & ACCOUNTING (TRUE DOUBLE-ENTRY)
-- ----------------------------------------------------------------------------
CREATE TABLE accounts (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    company_id          BIGINT UNSIGNED NOT NULL,
    parent_id           BIGINT UNSIGNED NULL,
    code                VARCHAR(40) NOT NULL,
    name                VARCHAR(180) NOT NULL,
    account_type        ENUM('ASSET','LIABILITY','EQUITY','REVENUE','EXPENSE') NOT NULL,
    is_group            TINYINT(1) NOT NULL DEFAULT 0,
    is_control_account  TINYINT(1) NOT NULL DEFAULT 0,
    currency_code       CHAR(3) NOT NULL DEFAULT 'USD',
    is_active           TINYINT(1) NOT NULL DEFAULT 1,
    PRIMARY KEY (id),
    UNIQUE KEY uq_acc_code (tenant_id, company_id, code),
    CONSTRAINT fk_acc_company FOREIGN KEY (company_id) REFERENCES companies(id),
    CONSTRAINT fk_acc_parent FOREIGN KEY (parent_id) REFERENCES accounts(id)
) ENGINE=InnoDB;

CREATE TABLE cost_centres (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    code            VARCHAR(50) NOT NULL,
    name            VARCHAR(160) NOT NULL,
    is_active       TINYINT(1) NOT NULL DEFAULT 1,
    PRIMARY KEY (id),
    UNIQUE KEY uq_cc_code (tenant_id, company_id, code)
) ENGINE=InnoDB;

CREATE TABLE journal_entries (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    company_id          BIGINT UNSIGNED NOT NULL,
    financial_period_id BIGINT UNSIGNED NOT NULL,
    entry_number        VARCHAR(60) NOT NULL,
    posting_date        DATE NOT NULL,
    source_module       VARCHAR(40) NOT NULL DEFAULT 'FINANCE',
    source_doc_type     VARCHAR(60) NULL,
    source_doc_id       BIGINT UNSIGNED NULL,
    currency_code       CHAR(3) NOT NULL DEFAULT 'USD',
    exchange_rate       DECIMAL(18,8) NOT NULL DEFAULT 1.00000000,
    total_debit         DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    total_credit        DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    status              ENUM('DRAFT','POSTED','REVERSED') NOT NULL DEFAULT 'DRAFT',
    reversed_entry_id   BIGINT UNSIGNED NULL,
    idempotency_key     VARCHAR(128) NULL,
    narration           VARCHAR(500) NULL,
    posted_by           BIGINT UNSIGNED NULL,
    posted_at           DATETIME(6) NULL,
    created_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_je_number (tenant_id, company_id, entry_number),
    UNIQUE KEY uq_je_idemp (tenant_id, company_id, idempotency_key),
    KEY idx_je_posting_date (tenant_id, company_id, posting_date, status),
    CONSTRAINT fk_je_company FOREIGN KEY (company_id) REFERENCES companies(id),
    CONSTRAINT fk_je_period FOREIGN KEY (financial_period_id) REFERENCES financial_periods(id),
    CONSTRAINT fk_je_reversed FOREIGN KEY (reversed_entry_id) REFERENCES journal_entries(id),
    CONSTRAINT chk_je_balanced CHECK (status <> 'POSTED' OR (total_debit = total_credit AND total_debit > 0))
) ENGINE=InnoDB;

CREATE TABLE journal_entry_lines (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    company_id          BIGINT UNSIGNED NOT NULL,
    journal_entry_id    BIGINT UNSIGNED NOT NULL,
    account_id          BIGINT UNSIGNED NOT NULL,
    cost_centre_id      BIGINT UNSIGNED NULL,
    party_type          ENUM('CUSTOMER','SUPPLIER','EMPLOYEE') NULL,
    party_id            BIGINT UNSIGNED NULL,
    debit_base          DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    credit_base         DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    debit_txn           DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    credit_txn          DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    line_memo           VARCHAR(300) NULL,
    PRIMARY KEY (id),
    KEY idx_jel_account (tenant_id, company_id, account_id, journal_entry_id),
    KEY idx_jel_party (tenant_id, company_id, party_type, party_id),
    CONSTRAINT fk_jel_je FOREIGN KEY (journal_entry_id) REFERENCES journal_entries(id),
    CONSTRAINT fk_jel_acc FOREIGN KEY (account_id) REFERENCES accounts(id),
    CONSTRAINT fk_jel_cc FOREIGN KEY (cost_centre_id) REFERENCES cost_centres(id),
    CONSTRAINT chk_jel_nonneg CHECK (debit_base >= 0 AND credit_base >= 0 AND NOT (debit_base > 0 AND credit_base > 0))
) ENGINE=InnoDB;

CREATE TABLE bank_accounts (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    company_id          BIGINT UNSIGNED NOT NULL,
    gl_account_id       BIGINT UNSIGNED NOT NULL,
    bank_name           VARCHAR(160) NOT NULL,
    account_number_mask VARCHAR(40) NOT NULL,
    ifsc_swift_code     VARCHAR(40) NULL,
    currency_code       CHAR(3) NOT NULL DEFAULT 'USD',
    is_active           TINYINT(1) NOT NULL DEFAULT 1,
    PRIMARY KEY (id),
    CONSTRAINT fk_bank_gl FOREIGN KEY (gl_account_id) REFERENCES accounts(id)
) ENGINE=InnoDB;

CREATE TABLE fixed_assets (
    id                      BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id               BIGINT UNSIGNED NOT NULL,
    company_id              BIGINT UNSIGNED NOT NULL,
    asset_code              VARCHAR(60) NOT NULL,
    name                    VARCHAR(200) NOT NULL,
    category_name           VARCHAR(100) NOT NULL,
    acquisition_date        DATE NOT NULL,
    acquisition_cost        DECIMAL(18,4) NOT NULL,
    salvage_value           DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    useful_life_months      SMALLINT UNSIGNED NOT NULL,
    depreciation_method     ENUM('STRAIGHT_LINE','DECLINING_BALANCE') NOT NULL DEFAULT 'STRAIGHT_LINE',
    accumulated_dep         DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    status                  ENUM('ACTIVE','DISPOSED','WRITTEN_OFF') NOT NULL DEFAULT 'ACTIVE',
    PRIMARY KEY (id),
    UNIQUE KEY uq_asset_code (tenant_id, company_id, asset_code)
) ENGINE=InnoDB;

CREATE TABLE budgets (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    fiscal_year_id  BIGINT UNSIGNED NOT NULL,
    cost_centre_id  BIGINT UNSIGNED NULL,
    account_id      BIGINT UNSIGNED NOT NULL,
    budget_amount   DECIMAL(18,4) NOT NULL,
    status          ENUM('DRAFT','APPROVED') NOT NULL DEFAULT 'DRAFT',
    PRIMARY KEY (id),
    KEY idx_budget_fy (tenant_id, company_id, fiscal_year_id, account_id),
    CONSTRAINT fk_budget_fy FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id),
    CONSTRAINT fk_budget_acc FOREIGN KEY (account_id) REFERENCES accounts(id)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- MODULE 04: INVENTORY & WAREHOUSE MANAGEMENT
-- ----------------------------------------------------------------------------
CREATE TABLE units_of_measurement (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    code            VARCHAR(20) NOT NULL,
    name            VARCHAR(80) NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_uom_code (tenant_id, code)
) ENGINE=InnoDB;

CREATE TABLE product_categories (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    parent_id       BIGINT UNSIGNED NULL,
    name            VARCHAR(140) NOT NULL,
    PRIMARY KEY (id),
    KEY idx_pcat_tenant (tenant_id, parent_id)
) ENGINE=InnoDB;

CREATE TABLE products (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    company_id          BIGINT UNSIGNED NOT NULL,
    sku                 VARCHAR(80) NOT NULL,
    name                VARCHAR(220) NOT NULL,
    product_type        ENUM('GOODS','SERVICE') NOT NULL DEFAULT 'GOODS',
    category_id         BIGINT UNSIGNED NULL,
    uom_id              BIGINT UNSIGNED NOT NULL,
    hsn_sac_code        VARCHAR(30) NULL,
    brand               VARCHAR(100) NULL,
    track_batch         TINYINT(1) NOT NULL DEFAULT 0,
    track_serial        TINYINT(1) NOT NULL DEFAULT 0,
    purchase_cost       DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    selling_price       DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    reorder_level       DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    sales_account_id    BIGINT UNSIGNED NULL,
    purchase_account_id BIGINT UNSIGNED NULL,
    inventory_account_id BIGINT UNSIGNED NULL,
    is_active           TINYINT(1) NOT NULL DEFAULT 1,
    created_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_product_sku (tenant_id, company_id, sku),
    CONSTRAINT fk_prod_uom FOREIGN KEY (uom_id) REFERENCES units_of_measurement(id)
) ENGINE=InnoDB;

CREATE TABLE product_variants (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    product_id      BIGINT UNSIGNED NOT NULL,
    variant_sku     VARCHAR(100) NOT NULL,
    attributes_json JSON NOT NULL,
    selling_price   DECIMAL(18,4) NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_variant_sku (tenant_id, variant_sku),
    CONSTRAINT fk_var_prod FOREIGN KEY (product_id) REFERENCES products(id)
) ENGINE=InnoDB;

CREATE TABLE warehouses (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    branch_id       BIGINT UNSIGNED NULL,
    code            VARCHAR(50) NOT NULL,
    name            VARCHAR(180) NOT NULL,
    is_default      TINYINT(1) NOT NULL DEFAULT 0,
    address_json    JSON NULL,
    is_active       TINYINT(1) NOT NULL DEFAULT 1,
    PRIMARY KEY (id),
    UNIQUE KEY uq_wh_code (tenant_id, company_id, code),
    CONSTRAINT fk_wh_company FOREIGN KEY (company_id) REFERENCES companies(id)
) ENGINE=InnoDB;

CREATE TABLE stock_batches (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    product_id      BIGINT UNSIGNED NOT NULL,
    batch_number    VARCHAR(80) NOT NULL,
    mfg_date        DATE NULL,
    expiry_date     DATE NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_batch (tenant_id, company_id, product_id, batch_number),
    KEY idx_batch_expiry (tenant_id, company_id, expiry_date)
) ENGINE=InnoDB;

CREATE TABLE stock_balances (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    warehouse_id    BIGINT UNSIGNED NOT NULL,
    product_id      BIGINT UNSIGNED NOT NULL,
    variant_id      BIGINT UNSIGNED NOT NULL DEFAULT 0,
    batch_id        BIGINT UNSIGNED NOT NULL DEFAULT 0,
    qty_on_hand     DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    qty_reserved    DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    avg_unit_cost   DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    updated_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_stock_bal (tenant_id, company_id, warehouse_id, product_id, variant_id, batch_id),
    CONSTRAINT fk_sb_wh FOREIGN KEY (warehouse_id) REFERENCES warehouses(id),
    CONSTRAINT fk_sb_prod FOREIGN KEY (product_id) REFERENCES products(id)
) ENGINE=InnoDB;

CREATE TABLE stock_ledger_entries (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    company_id          BIGINT UNSIGNED NOT NULL,
    warehouse_id        BIGINT UNSIGNED NOT NULL,
    product_id          BIGINT UNSIGNED NOT NULL,
    variant_id          BIGINT UNSIGNED NULL,
    batch_id            BIGINT UNSIGNED NULL,
    movement_type       ENUM('RECEIPT','ISSUE','TRANSFER_OUT','TRANSFER_IN','ADJUSTMENT','PROD_CONSUME','PROD_RECEIPT') NOT NULL,
    source_doc_type     VARCHAR(60) NOT NULL,
    source_doc_id       BIGINT UNSIGNED NOT NULL,
    qty_change          DECIMAL(18,4) NOT NULL,
    unit_cost           DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    value_change        DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    running_qty         DECIMAL(18,4) NOT NULL,
    journal_entry_id    BIGINT UNSIGNED NULL,
    posting_time        DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    KEY idx_sle_prod_wh_time (tenant_id, company_id, product_id, warehouse_id, posting_time),
    CONSTRAINT fk_sle_wh FOREIGN KEY (warehouse_id) REFERENCES warehouses(id),
    CONSTRAINT fk_sle_prod FOREIGN KEY (product_id) REFERENCES products(id)
) ENGINE=InnoDB;

CREATE TABLE stock_reservations (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    warehouse_id    BIGINT UNSIGNED NOT NULL,
    product_id      BIGINT UNSIGNED NOT NULL,
    source_doc_type VARCHAR(60) NOT NULL,
    source_doc_id   BIGINT UNSIGNED NOT NULL,
    qty_reserved    DECIMAL(18,4) NOT NULL,
    status          ENUM('ACTIVE','CONSUMED','RELEASED') NOT NULL DEFAULT 'ACTIVE',
    created_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    KEY idx_res_doc (tenant_id, company_id, source_doc_type, source_doc_id)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- MODULE 09 & 05: CRM & SALES MANAGEMENT
-- ----------------------------------------------------------------------------
CREATE TABLE customers (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    customer_code   VARCHAR(60) NOT NULL,
    customer_type   ENUM('INDIVIDUAL','CORPORATE') NOT NULL DEFAULT 'CORPORATE',
    name            VARCHAR(220) NOT NULL,
    tax_id          VARCHAR(64) NULL,
    email           VARCHAR(255) NULL,
    phone           VARCHAR(40) NULL,
    credit_limit    DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    payment_terms   SMALLINT UNSIGNED NOT NULL DEFAULT 30,
    is_active       TINYINT(1) NOT NULL DEFAULT 1,
    created_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_cust_code (tenant_id, company_id, customer_code)
) ENGINE=InnoDB;

CREATE TABLE crm_leads (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    lead_code       VARCHAR(60) NOT NULL,
    full_name       VARCHAR(180) NOT NULL,
    company_name    VARCHAR(200) NULL,
    email           VARCHAR(255) NULL,
    phone           VARCHAR(40) NULL,
    source          VARCHAR(80) NULL,
    score           SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    status          ENUM('NEW','CONTACTED','QUALIFIED','CONVERTED','LOST') NOT NULL DEFAULT 'NEW',
    assigned_to     BIGINT UNSIGNED NULL,
    converted_customer_id BIGINT UNSIGNED NULL,
    created_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    KEY idx_lead_status (tenant_id, company_id, status, assigned_to)
) ENGINE=InnoDB;

CREATE TABLE crm_opportunities (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    customer_id     BIGINT UNSIGNED NOT NULL,
    title           VARCHAR(220) NOT NULL,
    stage           VARCHAR(60) NOT NULL DEFAULT 'DISCOVERY',
    expected_value  DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    probability_pct DECIMAL(5,2) NOT NULL DEFAULT 10.00,
    expected_close  DATE NULL,
    owner_id        BIGINT UNSIGNED NULL,
    status          ENUM('OPEN','WON','LOST') NOT NULL DEFAULT 'OPEN',
    created_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    KEY idx_opp_stage (tenant_id, company_id, status, stage),
    CONSTRAINT fk_opp_cust FOREIGN KEY (customer_id) REFERENCES customers(id)
) ENGINE=InnoDB;

CREATE TABLE support_tickets (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    ticket_number   VARCHAR(60) NOT NULL,
    customer_id     BIGINT UNSIGNED NOT NULL,
    subject         VARCHAR(255) NOT NULL,
    priority        ENUM('LOW','MEDIUM','HIGH','CRITICAL') NOT NULL DEFAULT 'MEDIUM',
    status          ENUM('OPEN','IN_PROGRESS','ESCALATED','RESOLVED','CLOSED') NOT NULL DEFAULT 'OPEN',
    sla_due_at      DATETIME(6) NULL,
    assigned_to     BIGINT UNSIGNED NULL,
    created_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_ticket_no (tenant_id, company_id, ticket_number),
    CONSTRAINT fk_ticket_cust FOREIGN KEY (customer_id) REFERENCES customers(id)
) ENGINE=InnoDB;

CREATE TABLE sales_orders (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    order_number    VARCHAR(60) NOT NULL,
    customer_id     BIGINT UNSIGNED NOT NULL,
    order_date      DATE NOT NULL,
    currency_code   CHAR(3) NOT NULL DEFAULT 'USD',
    subtotal        DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    tax_total       DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    grand_total     DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    status          ENUM('DRAFT','PENDING_APPROVAL','CONFIRMED','PARTIAL_DELIVERED','DELIVERED','INVOICED','CANCELLED') NOT NULL DEFAULT 'DRAFT',
    version         INT UNSIGNED NOT NULL DEFAULT 1,
    created_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_so_no (tenant_id, company_id, order_number),
    KEY idx_so_cust_status (tenant_id, company_id, customer_id, status),
    CONSTRAINT fk_so_cust FOREIGN KEY (customer_id) REFERENCES customers(id)
) ENGINE=InnoDB;

CREATE TABLE sales_order_lines (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    sales_order_id  BIGINT UNSIGNED NOT NULL,
    product_id      BIGINT UNSIGNED NOT NULL,
    qty_ordered     DECIMAL(18,4) NOT NULL,
    qty_delivered   DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    unit_price      DECIMAL(18,4) NOT NULL,
    discount_amount DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    tax_amount      DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    line_total      DECIMAL(18,4) NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT fk_sol_so FOREIGN KEY (sales_order_id) REFERENCES sales_orders(id) ON DELETE CASCADE,
    CONSTRAINT fk_sol_prod FOREIGN KEY (product_id) REFERENCES products(id)
) ENGINE=InnoDB;

CREATE TABLE sales_invoices (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    company_id          BIGINT UNSIGNED NOT NULL,
    invoice_number      VARCHAR(60) NOT NULL,
    customer_id         BIGINT UNSIGNED NOT NULL,
    sales_order_id      BIGINT UNSIGNED NULL,
    invoice_date        DATE NOT NULL,
    due_date            DATE NOT NULL,
    grand_total         DECIMAL(18,4) NOT NULL,
    paid_amount         DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    status              ENUM('DRAFT','POSTED','PARTIAL_PAID','PAID','CANCELLED') NOT NULL DEFAULT 'DRAFT',
    journal_entry_id    BIGINT UNSIGNED NULL,
    created_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_sinv_no (tenant_id, company_id, invoice_number),
    KEY idx_sinv_due (tenant_id, company_id, status, due_date),
    CONSTRAINT fk_sinv_cust FOREIGN KEY (customer_id) REFERENCES customers(id),
    CONSTRAINT fk_sinv_je FOREIGN KEY (journal_entry_id) REFERENCES journal_entries(id)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- MODULE 06: PROCUREMENT & PURCHASE
-- ----------------------------------------------------------------------------
CREATE TABLE suppliers (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    supplier_code   VARCHAR(60) NOT NULL,
    company_name    VARCHAR(220) NOT NULL,
    gstin_tax_id    VARCHAR(64) NULL,
    pan_number      VARCHAR(40) NULL,
    email           VARCHAR(255) NULL,
    phone           VARCHAR(40) NULL,
    bank_details_json JSON NULL,
    payment_terms   SMALLINT UNSIGNED NOT NULL DEFAULT 30,
    status          ENUM('ACTIVE','ON_HOLD','INACTIVE') NOT NULL DEFAULT 'ACTIVE',
    created_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_sup_code (tenant_id, company_id, supplier_code)
) ENGINE=InnoDB;

CREATE TABLE purchase_orders (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    po_number       VARCHAR(60) NOT NULL,
    supplier_id     BIGINT UNSIGNED NOT NULL,
    order_date      DATE NOT NULL,
    expected_date   DATE NULL,
    grand_total     DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    status          ENUM('DRAFT','PENDING_APPROVAL','APPROVED','PARTIAL_RECEIVED','RECEIVED','CLOSED','CANCELLED') NOT NULL DEFAULT 'DRAFT',
    created_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_po_no (tenant_id, company_id, po_number),
    KEY idx_po_sup_status (tenant_id, company_id, supplier_id, status),
    CONSTRAINT fk_po_sup FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
) ENGINE=InnoDB;

CREATE TABLE goods_receipt_notes (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    company_id          BIGINT UNSIGNED NOT NULL,
    grn_number          VARCHAR(60) NOT NULL,
    purchase_order_id   BIGINT UNSIGNED NOT NULL,
    warehouse_id        BIGINT UNSIGNED NOT NULL,
    received_date       DATE NOT NULL,
    qc_status           ENUM('PENDING','PASSED','REJECTED') NOT NULL DEFAULT 'PENDING',
    status              ENUM('DRAFT','POSTED') NOT NULL DEFAULT 'DRAFT',
    journal_entry_id    BIGINT UNSIGNED NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_grn_no (tenant_id, company_id, grn_number),
    CONSTRAINT fk_grn_po FOREIGN KEY (purchase_order_id) REFERENCES purchase_orders(id),
    CONSTRAINT fk_grn_wh FOREIGN KEY (warehouse_id) REFERENCES warehouses(id)
) ENGINE=InnoDB;

CREATE TABLE vendor_invoices (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    company_id          BIGINT UNSIGNED NOT NULL,
    bill_number         VARCHAR(60) NOT NULL,
    supplier_id         BIGINT UNSIGNED NOT NULL,
    purchase_order_id   BIGINT UNSIGNED NULL,
    grn_id              BIGINT UNSIGNED NULL,
    bill_date           DATE NOT NULL,
    due_date            DATE NOT NULL,
    grand_total         DECIMAL(18,4) NOT NULL,
    paid_amount         DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    three_way_match     ENUM('NOT_APPLICABLE','MATCHED','MATCH_EXCEPTION','OVERRIDDEN') NOT NULL DEFAULT 'NOT_APPLICABLE',
    status              ENUM('DRAFT','POSTED','PARTIAL_PAID','PAID','CANCELLED') NOT NULL DEFAULT 'DRAFT',
    journal_entry_id    BIGINT UNSIGNED NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_vbill_no (tenant_id, company_id, bill_number),
    KEY idx_vbill_due (tenant_id, company_id, status, due_date),
    CONSTRAINT fk_vbill_sup FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- MODULE 07: MANUFACTURING & PRODUCTION
-- ----------------------------------------------------------------------------
CREATE TABLE work_centres (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    company_id          BIGINT UNSIGNED NOT NULL,
    code                VARCHAR(50) NOT NULL,
    name                VARCHAR(160) NOT NULL,
    hourly_cost_rate    DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    capacity_per_day    DECIMAL(10,2) NOT NULL DEFAULT 8.00,
    is_active           TINYINT(1) NOT NULL DEFAULT 1,
    PRIMARY KEY (id),
    UNIQUE KEY uq_wc_code (tenant_id, company_id, code)
) ENGINE=InnoDB;

CREATE TABLE bills_of_material (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    company_id          BIGINT UNSIGNED NOT NULL,
    bom_code            VARCHAR(60) NOT NULL,
    finished_product_id BIGINT UNSIGNED NOT NULL,
    output_qty          DECIMAL(18,4) NOT NULL DEFAULT 1.0000,
    is_active           TINYINT(1) NOT NULL DEFAULT 1,
    PRIMARY KEY (id),
    UNIQUE KEY uq_bom_code (tenant_id, company_id, bom_code),
    CONSTRAINT fk_bom_prod FOREIGN KEY (finished_product_id) REFERENCES products(id)
) ENGINE=InnoDB;

CREATE TABLE bom_lines (
    id                      BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id               BIGINT UNSIGNED NOT NULL,
    bom_id                  BIGINT UNSIGNED NOT NULL,
    component_product_id    BIGINT UNSIGNED NOT NULL,
    qty_required            DECIMAL(18,4) NOT NULL,
    scrap_pct               DECIMAL(6,2) NOT NULL DEFAULT 0.00,
    PRIMARY KEY (id),
    CONSTRAINT fk_boml_bom FOREIGN KEY (bom_id) REFERENCES bills_of_material(id) ON DELETE CASCADE,
    CONSTRAINT fk_boml_comp FOREIGN KEY (component_product_id) REFERENCES products(id)
) ENGINE=InnoDB;

CREATE TABLE production_orders (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    company_id          BIGINT UNSIGNED NOT NULL,
    order_number        VARCHAR(60) NOT NULL,
    bom_id              BIGINT UNSIGNED NOT NULL,
    planned_qty         DECIMAL(18,4) NOT NULL,
    produced_qty        DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    scrap_qty           DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    planned_start       DATE NOT NULL,
    planned_end         DATE NOT NULL,
    status              ENUM('PLANNED','MATERIAL_BLOCKED','IN_PROGRESS','QC_PENDING','COMPLETED','CANCELLED') NOT NULL DEFAULT 'PLANNED',
    created_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_prod_order_no (tenant_id, company_id, order_number),
    KEY idx_prod_status (tenant_id, company_id, status, planned_end),
    CONSTRAINT fk_po_bom FOREIGN KEY (bom_id) REFERENCES bills_of_material(id)
) ENGINE=InnoDB;

CREATE TABLE production_exceptions (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    company_id          BIGINT UNSIGNED NOT NULL,
    production_order_id BIGINT UNSIGNED NULL,
    severity            ENUM('LOW','MEDIUM','HIGH','CRITICAL') NOT NULL,
    category            VARCHAR(60) NOT NULL,
    title               VARCHAR(220) NOT NULL,
    owner_user_id       BIGINT UNSIGNED NULL,
    status              ENUM('OPEN','IN_PROGRESS','RESOLVED') NOT NULL DEFAULT 'OPEN',
    resolved_at         DATETIME(6) NULL,
    created_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    KEY idx_pexc_status (tenant_id, company_id, status, severity)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- MODULE 02: HR & PAYROLL
-- ----------------------------------------------------------------------------
CREATE TABLE employees (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    company_id          BIGINT UNSIGNED NOT NULL,
    user_id             BIGINT UNSIGNED NULL,
    employee_code       VARCHAR(50) NOT NULL,
    first_name          VARCHAR(100) NOT NULL,
    last_name           VARCHAR(100) NOT NULL,
    email               VARCHAR(255) NOT NULL,
    department_id       BIGINT UNSIGNED NULL,
    designation         VARCHAR(120) NULL,
    manager_id          BIGINT UNSIGNED NULL,
    date_of_joining     DATE NOT NULL,
    employment_status   ENUM('ACTIVE','ON_NOTICE','RESIGNED','TERMINATED') NOT NULL DEFAULT 'ACTIVE',
    created_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_emp_code (tenant_id, company_id, employee_code),
    CONSTRAINT fk_emp_dept FOREIGN KEY (department_id) REFERENCES departments(id),
    CONSTRAINT fk_emp_mgr FOREIGN KEY (manager_id) REFERENCES employees(id)
) ENGINE=InnoDB;

CREATE TABLE attendance_logs (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    employee_id     BIGINT UNSIGNED NOT NULL,
    attendance_date DATE NOT NULL,
    clock_in        DATETIME(6) NULL,
    clock_out       DATETIME(6) NULL,
    work_mode       ENUM('OFFICE','WFH','FIELD','BIOMETRIC') NOT NULL DEFAULT 'OFFICE',
    status          ENUM('PRESENT','ABSENT','HALF_DAY','ON_LEAVE','LATE') NOT NULL DEFAULT 'PRESENT',
    overtime_mins   INT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    UNIQUE KEY uq_att_emp_date (tenant_id, company_id, employee_id, attendance_date),
    CONSTRAINT fk_att_emp FOREIGN KEY (employee_id) REFERENCES employees(id)
) ENGINE=InnoDB;

CREATE TABLE leave_applications (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    employee_id     BIGINT UNSIGNED NOT NULL,
    leave_type_code VARCHAR(40) NOT NULL,
    start_date      DATE NOT NULL,
    end_date        DATE NOT NULL,
    total_days      DECIMAL(5,2) NOT NULL,
    status          ENUM('PENDING','APPROVED','REJECTED','CANCELLED') NOT NULL DEFAULT 'PENDING',
    approved_by     BIGINT UNSIGNED NULL,
    created_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    KEY idx_leave_emp_status (tenant_id, company_id, employee_id, status),
    CONSTRAINT fk_leave_emp FOREIGN KEY (employee_id) REFERENCES employees(id)
) ENGINE=InnoDB;

CREATE TABLE payroll_runs (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    company_id          BIGINT UNSIGNED NOT NULL,
    payroll_month       CHAR(7) NOT NULL, -- YYYY-MM
    total_gross         DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    total_deductions    DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    total_net           DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    status              ENUM('DRAFT','APPROVED','POSTED','PAID') NOT NULL DEFAULT 'DRAFT',
    journal_entry_id    BIGINT UNSIGNED NULL,
    created_at          DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_payroll_month (tenant_id, company_id, payroll_month),
    CONSTRAINT fk_prun_je FOREIGN KEY (journal_entry_id) REFERENCES journal_entries(id)
) ENGINE=InnoDB;

CREATE TABLE payslips (
    id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id           BIGINT UNSIGNED NOT NULL,
    company_id          BIGINT UNSIGNED NOT NULL,
    payroll_run_id      BIGINT UNSIGNED NOT NULL,
    employee_id         BIGINT UNSIGNED NOT NULL,
    gross_pay           DECIMAL(18,4) NOT NULL,
    total_deductions    DECIMAL(18,4) NOT NULL,
    net_pay             DECIMAL(18,4) NOT NULL,
    breakdown_json      JSON NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_payslip_emp (payroll_run_id, employee_id),
    CONSTRAINT fk_ps_run FOREIGN KEY (payroll_run_id) REFERENCES payroll_runs(id),
    CONSTRAINT fk_ps_emp FOREIGN KEY (employee_id) REFERENCES employees(id)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- MODULE 08: PROJECT MANAGEMENT
-- ----------------------------------------------------------------------------
CREATE TABLE projects (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    project_code    VARCHAR(60) NOT NULL,
    name            VARCHAR(220) NOT NULL,
    customer_id     BIGINT UNSIGNED NULL,
    cost_centre_id  BIGINT UNSIGNED NULL,
    budget_amount   DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    start_date      DATE NULL,
    end_date        DATE NULL,
    health_status   ENUM('ON_TRACK','AT_RISK','CRITICAL') NOT NULL DEFAULT 'ON_TRACK',
    status          ENUM('PLANNED','ACTIVE','ON_HOLD','COMPLETED','CANCELLED') NOT NULL DEFAULT 'PLANNED',
    created_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_proj_code (tenant_id, company_id, project_code)
) ENGINE=InnoDB;

CREATE TABLE project_tasks (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    project_id      BIGINT UNSIGNED NOT NULL,
    parent_task_id  BIGINT UNSIGNED NULL,
    title           VARCHAR(240) NOT NULL,
    assignee_id     BIGINT UNSIGNED NULL,
    due_date        DATE NULL,
    estimated_hours DECIMAL(8,2) NOT NULL DEFAULT 0.00,
    status          ENUM('TODO','IN_PROGRESS','REVIEW','DONE','BLOCKED') NOT NULL DEFAULT 'TODO',
    PRIMARY KEY (id),
    KEY idx_ptask_proj (tenant_id, project_id, status),
    CONSTRAINT fk_ptask_proj FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE timesheets (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    tenant_id       BIGINT UNSIGNED NOT NULL,
    company_id      BIGINT UNSIGNED NOT NULL,
    project_id      BIGINT UNSIGNED NOT NULL,
    task_id         BIGINT UNSIGNED NULL,
    employee_id     BIGINT UNSIGNED NOT NULL,
    work_date       DATE NOT NULL,
    hours_logged    DECIMAL(6,2) NOT NULL,
    is_billable     TINYINT(1) NOT NULL DEFAULT 1,
    status          ENUM('DRAFT','SUBMITTED','APPROVED','REJECTED') NOT NULL DEFAULT 'DRAFT',
    PRIMARY KEY (id),
    KEY idx_ts_proj_date (tenant_id, company_id, project_id, work_date),
    CONSTRAINT fk_ts_proj FOREIGN KEY (project_id) REFERENCES projects(id),
    CONSTRAINT fk_ts_emp FOREIGN KEY (employee_id) REFERENCES employees(id)
) ENGINE=InnoDB;
