# RSR TECH ERP — Security Architecture

**Document Owner:** Agent 12 (Security Engineer) & Agent 01 (CTO)  
**Version:** 1.0.0-foundation  
**Status:** Under Review

---

## 1. Security Principles

1. **Zero Frontend Trust:** Every API endpoint enforces authentication, tenant scope, company scope, and RBAC permissions on the backend. Frontend visibility is purely ergonomic.
2. **Least Privilege & Realm Separation:** Tenant users cannot access `/api/v1/platform/*`. Platform administrators cannot read tenant business tables unless performing an explicitly audited, time-bounded, break-glass support session.
3. **Defence in Depth:** Strict input validation (Pydantic v2), parameterised SQLAlchemy queries, HTTPS/TLS 1.3, rate limiting, CSRF/XSS mitigations, and immutable audit trails.

---

## 2. Authentication & Session Management

- **Password Hashing:** `Argon2id` (memory-hard, OWASP recommended) with per-user salt; minimum password policy enforced (length >= 12, complexity, breached-password check hook).
- **Access & Refresh Tokens:**
  - Short-lived JWT Access Token (15 minutes), signed with RS256 (asymmetric key pair rotated via JWKS).
  - Opaque Refresh Token (7–30 days), stored as SHA-256 hash in MySQL `user_sessions` with **strict refresh-token rotation** and reuse detection (reusing a rotated token revokes the entire token family).
- **Multi-Factor Authentication (MFA):** TOTP (RFC 6238, e.g. Authenticator apps) mandatory for Platform Admins and Finance/Tenant Admins; configurable for standard users; encrypted recovery codes.
- **Account Security:** Email verification on signup, signed time-limited password reset tokens, brute-force lockout with exponential backoff, and full `login_history` (IP, user agent, geo/status).

---

## 3. Granular RBAC Authorisation Model

Permissions follow a structured `module:resource:action` taxonomy (e.g., `finance:journal:post`, `procurement:po:approve`, `inventory:stock:adjust`).

### Hierarchical Scope Enforcement
Every user-role assignment (`user_roles`) is bound to an explicit scope:
1. **Platform Level** (`scope_type = PLATFORM`) — Platform Console only.
2. **Tenant Level** (`scope_type = TENANT`) — All companies within the tenant.
3. **Company Level** (`scope_type = COMPANY`) — Restricted to specific `company_id`(s).
4. **Branch Level** (`scope_type = BRANCH`) — Restricted to specific `branch_id`(s).
5. **Department Level** (`scope_type = DEPARTMENT`) — Restricted to specific `department_id`(s).
6. **Record / Ownership Level** — Optional policy check (e.g., `own_records_only` for sales reps viewing their own CRM leads or employees viewing only their own payslips).

### Backend Dependency Enforcement
FastAPI route handlers declare `Depends(require_permission("sales:order:approve", scope="company"))`. The dependency validates:
- Valid active session & tenant status (`ACTIVE` or `TRIAL`).
- Active company header (`X-Company-Id`) is authorised for the user.
- Effective permission set grants the required action within the requested scope.

---

## 4. Data Protection & Cryptography

- **In Transit:** TLS 1.3 enforced at Nginx; HSTS enabled; internal service traffic encrypted where crossing network boundaries.
- **At Rest:** MySQL InnoDB tablespace encryption + encrypted EBS/disk volumes; sensitive columns (integration API keys, SMTP passwords, biometric secrets, MFA seeds, bank tokens) encrypted at the application layer with **AES-256-GCM** using KMS-managed envelope keys (`APP_MASTER_KEY` never stored in Git or DB).
- **PII & Privacy:** Payroll, salary, tax IDs (PAN/SSN), and employee documents restricted to explicit HR/Finance permissions; masked in logs and non-privileged views.

---

## 5. Application & API Security Controls

- **SQL Injection Prevention:** 100% SQLAlchemy ORM / bound parameters; raw SQL prohibited except in reviewed migrations or read-only parameterised reporting queries.
- **XSS & CSP:** Strict `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, React default escaping, sanitised rich-text if used.
- **CSRF:** Refresh tokens in `HttpOnly; Secure; SameSite=Strict` cookies (web) paired with `X-CSRF-Token` double-submit check on refresh/logout, or `Authorization: Bearer` header for API/mobile.
- **Rate Limiting:** Tiered Redis-backed rate limits at Nginx + FastAPI (strict limits on `/auth/login`, `/auth/forgot-password`, `/public/demo-requests`, and export endpoints).
- **Secure Document Upload:** Strict MIME + magic-byte validation, file-size limits, randomised UUID storage keys, antivirus scan hook, and short-lived pre-signed download URLs authorised per request.

---

## 6. Audit Logging & Security Monitoring

Every create/update/delete/approve/post/export/login/permission-change event writes an **append-only** record to `audit_logs`:
- `tenant_id`, `company_id`, `actor_user_id`, `actor_type` (`TENANT_USER` | `PLATFORM_ADMIN` | `SYSTEM`)
- `module`, `entity_type`, `entity_id`, `action`
- `before_snapshot` (JSON, redacted secrets), `after_snapshot` (JSON)
- `ip_address`, `user_agent`, `request_id`, `created_at` (UTC)

Audit logs are immutable (no `UPDATE` or `DELETE` granted to the application DB role on `audit_logs`).
