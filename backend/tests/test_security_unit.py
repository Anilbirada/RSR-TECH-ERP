import pytest
import pyotp
from app.core.security import (
    create_access_token,
    decode_access_token,
    decrypt_secret,
    encrypt_secret,
    generate_totp_secret,
    hash_password,
    verify_password,
    verify_totp_code,
)
from app.core.tenant import TenantContext, get_tenant_context, require_tenant_context, reset_tenant_context, set_tenant_context
from app.main import app


def test_argon2id_password_hashing():
    h = hash_password("EnterprisePass#2026")
    assert h.startswith("$argon2id$")
    assert verify_password("EnterprisePass#2026", h) is True
    assert verify_password("WrongPassword", h) is False


def test_jwt_realm_and_tenant_claims():
    t_tok = create_access_token(subject="42", realm="tenant", tenant_id=7)
    decoded = decode_access_token(t_tok)
    assert decoded["sub"] == "42"
    assert decoded["realm"] == "tenant"
    assert decoded["tid"] == 7

    p_tok = create_access_token(subject="1", realm="platform", extra_claims={"role": "SUPER_ADMIN"})
    p_dec = decode_access_token(p_tok)
    assert p_dec["realm"] == "platform"
    assert "tid" not in p_dec


def test_totp_mfa_and_envelope_encryption():
    secret = generate_totp_secret()
    enc = encrypt_secret(secret)
    assert secret.encode() not in enc
    dec = decrypt_secret(enc)
    assert dec == secret
    code = pyotp.TOTP(secret).now()
    assert verify_totp_code(secret, code) is True


def test_tenant_context_fail_closed():
    assert get_tenant_context() is None
    with pytest.raises(RuntimeError):
        require_tenant_context()

    tok = set_tenant_context(TenantContext(tenant_id=99, company_id=5))
    try:
        ctx = require_tenant_context()
        assert ctx.tenant_id == 99
        assert ctx.company_id == 5
    finally:
        reset_tenant_context(tok)
    assert get_tenant_context() is None


def test_openapi_registers_month2_routes():
    paths = set(app.openapi()["paths"].keys())
    expected = {
        "/health/live",
        "/health/ready",
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
        "/api/v1/auth/mfa/setup",
        "/api/v1/org/companies",
        "/api/v1/org/branches",
        "/api/v1/org/departments",
        "/api/v1/org/fiscal-years",
        "/api/v1/admin/users",
        "/api/v1/admin/roles",
        "/api/v1/admin/audit-logs",
        "/api/v1/platform/dashboard",
        "/api/v1/platform/tenants",
        "/api/v1/public/demo-requests",
    }
    assert expected.issubset(paths)
