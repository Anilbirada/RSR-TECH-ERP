import uuid
import pyotp
from app.core.security import hash_password
from app.core.tenant import TenantContext, reset_tenant_context, set_tenant_context
from app.modules.administration.models import Permission, Role, RolePermission, User, UserRole
from app.modules.organisation.models import Company, Organisation
from app.modules.platform_console.models import Currency, PlatformUser, Tenant


def _seed_two_tenants(PlatSession, TenSession):
    with PlatSession() as pdb:
        if not pdb.get(Currency, "USD"):
            pdb.add(Currency(code="USD", name="US Dollar", symbol="$", decimal_places=2))
        if not pdb.query(PlatformUser).filter_by(email="plat@rsrtech.com").first():
            pdb.add(
                PlatformUser(
                    email="plat@rsrtech.com",
                    full_name="Platform Super",
                    password_hash=hash_password("PlatSecret#2026"),
                    role="SUPER_ADMIN",
                )
            )
        t_a = Tenant(
            public_id=str(uuid.uuid4()),
            slug=f"tenant-a-{uuid.uuid4().hex[:6]}",
            name="Tenant Alpha Corp",
            status="ACTIVE",
            isolation_mode="SHARED_DB",
            primary_email="admin@alpha.test",
        )
        t_b = Tenant(
            public_id=str(uuid.uuid4()),
            slug=f"tenant-b-{uuid.uuid4().hex[:6]}",
            name="Tenant Beta LLC",
            status="ACTIVE",
            isolation_mode="SHARED_DB",
            primary_email="admin@beta.test",
        )
        pdb.add_all([t_a, t_b])
        pdb.commit()
        return t_a, t_b


def _seed_tenant_admin(TenSession, tenant_id: int, email: str, org_code: str, comp_code: str):
    tok = set_tenant_context(TenantContext(tenant_id=tenant_id))
    try:
        with TenSession() as tdb:
            star = tdb.query(Permission).filter_by(code="*").first()
            if not star:
                star = Permission(code="*", module_name="system", description="Super")
                tdb.add(star)
                tdb.flush()
            org = Organisation(tenant_id=tenant_id, code=org_code, name=f"Org {org_code}")
            tdb.add(org)
            tdb.flush()
            comp = Company(tenant_id=tenant_id, organisation_id=org.id, code=comp_code, legal_name=f"Comp {comp_code}")
            tdb.add(comp)
            tdb.flush()
            role = Role(tenant_id=tenant_id, code="ADMIN", name="Admin", is_system=True)
            tdb.add(role)
            tdb.flush()
            tdb.add(RolePermission(role_id=role.id, permission_id=star.id))
            user = User(
                tenant_id=tenant_id,
                email=email,
                full_name="Admin User",
                password_hash=hash_password("StrongPass#2026"),
                default_company_id=comp.id,
            )
            tdb.add(user)
            tdb.flush()
            tdb.add(UserRole(tenant_id=tenant_id, user_id=user.id, role_id=role.id, scope_type="TENANT"))
            tdb.commit()
            return org.id, comp.id, user.id
    finally:
        reset_tenant_context(tok)


def test_auth_refresh_rotation_and_reuse_revocation(client):
    tc, PlatSession, TenSession = client
    t_a, _ = _seed_two_tenants(PlatSession, TenSession)
    _seed_tenant_admin(TenSession, t_a.id, "alpha@test.com", "ORG-A", "COMP-A")

    r = tc.post("/api/v1/auth/login", json={"tenant_slug": t_a.slug, "email": "alpha@test.com", "password": "StrongPass#2026"})
    assert r.status_code == 200
    rt1 = r.json()["data"]["refresh_token"]

    # Rotate once -> succeeds
    r2 = tc.post("/api/v1/auth/refresh", json={"tenant_slug": t_a.slug, "refresh_token": rt1})
    assert r2.status_code == 200
    rt2 = r2.json()["data"]["refresh_token"]
    assert rt2 != rt1

    # Replay old token rt1 -> detects reuse and revokes family
    r_reuse = tc.post("/api/v1/auth/refresh", json={"tenant_slug": t_a.slug, "refresh_token": rt1})
    assert r_reuse.status_code == 401
    assert r_reuse.json()["error"]["code"] == "AUTH_TOKEN_REUSE"

    # Subsequent use of rt2 must also fail because entire family was revoked
    r_after = tc.post("/api/v1/auth/refresh", json={"tenant_slug": t_a.slug, "refresh_token": rt2})
    assert r_after.status_code == 401


def test_mfa_setup_and_login_enforcement(client):
    tc, PlatSession, TenSession = client
    t_a, _ = _seed_two_tenants(PlatSession, TenSession)
    _seed_tenant_admin(TenSession, t_a.id, "mfa@test.com", "ORG-M", "COMP-M")

    login = tc.post("/api/v1/auth/login", json={"tenant_slug": t_a.slug, "email": "mfa@test.com", "password": "StrongPass#2026"})
    token = login.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    setup = tc.post("/api/v1/auth/mfa/setup", headers=headers)
    assert setup.status_code == 200
    secret = setup.json()["data"]["secret"]

    code = pyotp.TOTP(secret).now()
    enable = tc.post("/api/v1/auth/mfa/enable", headers=headers, json={"totp_code": code})
    assert enable.status_code == 200

    # Login without TOTP now fails
    no_mfa = tc.post("/api/v1/auth/login", json={"tenant_slug": t_a.slug, "email": "mfa@test.com", "password": "StrongPass#2026"})
    assert no_mfa.status_code == 401
    assert no_mfa.json()["error"]["code"] == "MFA_REQUIRED"

    # Login with valid TOTP succeeds
    with_mfa = tc.post(
        "/api/v1/auth/login",
        json={"tenant_slug": t_a.slug, "email": "mfa@test.com", "password": "StrongPass#2026", "totp_code": pyotp.TOTP(secret).now()},
    )
    assert with_mfa.status_code == 200


def test_strict_cross_tenant_isolation_and_realm_separation(client):
    tc, PlatSession, TenSession = client
    t_a, t_b = _seed_two_tenants(PlatSession, TenSession)
    _, comp_a, _ = _seed_tenant_admin(TenSession, t_a.id, "iso-a@test.com", "ORG-IA", "COMP-IA")
    _, comp_b, _ = _seed_tenant_admin(TenSession, t_b.id, "iso-b@test.com", "ORG-IB", "COMP-IB")

    tok_a = tc.post("/api/v1/auth/login", json={"tenant_slug": t_a.slug, "email": "iso-a@test.com", "password": "StrongPass#2026"}).json()["data"]["access_token"]
    tok_b = tc.post("/api/v1/auth/login", json={"tenant_slug": t_b.slug, "email": "iso-b@test.com", "password": "StrongPass#2026"}).json()["data"]["access_token"]

    # Create branch in Tenant B
    br_b = tc.post(
        "/api/v1/org/branches",
        headers={"Authorization": f"Bearer {tok_b}", "X-Company-Id": str(comp_b)},
        json={"code": "B-SECRET", "name": "Beta Confidential HQ"},
    )
    assert br_b.status_code == 201

    # Tenant A listing companies sees ONLY COMP-IA (never COMP-IB)
    comps_a = tc.get("/api/v1/org/companies", headers={"Authorization": f"Bearer {tok_a}"}).json()["data"]
    assert len(comps_a) == 1
    assert comps_a[0]["code"] == "COMP-IA"

    # Tenant A attempting to access Platform Console is blocked (403)
    plat_attempt = tc.get("/api/v1/platform/tenants", headers={"Authorization": f"Bearer {tok_a}"})
    assert plat_attempt.status_code == 403
