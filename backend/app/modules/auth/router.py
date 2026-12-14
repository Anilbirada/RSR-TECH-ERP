import uuid
from datetime import timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.audit import log_tenant_audit
from app.core.config import get_settings
from app.core.database import get_platform_db, get_tenant_db, utcnow
from app.core.deps import AuthenticatedTenantUser, get_current_tenant_user
from app.core.responses import AppError, success_response
from app.core.security import (
    create_access_token,
    decrypt_secret,
    encrypt_secret,
    generate_refresh_token,
    generate_totp_secret,
    hash_token,
    totp_provisioning_uri,
    verify_password,
    verify_totp_code,
)
from app.core.tenant import TenantContext, reset_tenant_context, set_tenant_context
from app.modules.administration.models import User, UserSession
from app.modules.organisation.models import Company
from app.modules.platform_console.models import Tenant

router = APIRouter(prefix="/auth", tags=["Authentication"])


class TenantLoginRequest(BaseModel):
    tenant_slug: str = Field(..., min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(..., min_length=6)
    totp_code: Optional[str] = None


class RefreshRequest(BaseModel):
    tenant_slug: str = Field(..., min_length=2, max_length=80)
    refresh_token: str = Field(..., min_length=16)


class MfaVerifyRequest(BaseModel):
    totp_code: str = Field(..., min_length=6, max_length=8)


@router.post("/login")
def tenant_login(
    body: TenantLoginRequest,
    request: Request,
    platform_db: Session = Depends(get_platform_db),
    tenant_db: Session = Depends(get_tenant_db),
):
    tenant = platform_db.scalar(select(Tenant).where(Tenant.slug == body.tenant_slug.lower().strip()))
    if not tenant:
        raise AppError("AUTH_INVALID_CREDENTIALS", "Invalid tenant, email, or password.", status_code=401)
    if tenant.status not in ("TRIAL", "ACTIVE"):
        raise AppError("TENANT_INACTIVE", "Tenant account is suspended or inactive.", status_code=403)

    token = set_tenant_context(TenantContext(tenant_id=tenant.id, isolation_mode=tenant.isolation_mode))
    try:
        user = tenant_db.scalar(select(User).where(User.email == body.email.lower().strip()))
        if not user or not user.is_active:
            raise AppError("AUTH_INVALID_CREDENTIALS", "Invalid tenant, email, or password.", status_code=401)

        now = utcnow()
        if user.locked_until and user.locked_until > now:
            raise AppError("AUTH_LOCKED", "Account temporarily locked due to failed login attempts.", status_code=423)

        if not verify_password(body.password, user.password_hash):
            user.failed_attempts += 1
            if user.failed_attempts >= 5:
                user.locked_until = now + timedelta(minutes=15)
            tenant_db.commit()
            raise AppError("AUTH_INVALID_CREDENTIALS", "Invalid tenant, email, or password.", status_code=401)

        if user.mfa_enabled:
            if not body.totp_code:
                raise AppError("MFA_REQUIRED", "Multi-factor authentication code is required.", status_code=401)
            secret = decrypt_secret(user.mfa_secret_enc) if user.mfa_secret_enc else ""
            if not verify_totp_code(secret, body.totp_code):
                raise AppError("MFA_INVALID", "Invalid MFA verification code.", status_code=401)

        user.failed_attempts = 0
        user.locked_until = None
        user.last_login_at = now

        settings = get_settings()
        access_token = create_access_token(subject=str(user.id), realm="tenant", tenant_id=tenant.id)
        raw_refresh = generate_refresh_token()
        session_row = UserSession(
            tenant_id=tenant.id,
            user_id=user.id,
            token_family_id=str(uuid.uuid4()),
            refresh_token_hash=hash_token(raw_refresh),
            ip_address=request.client.host if request.client else None,
            user_agent=(request.headers.get("user-agent") or "")[:300],
            expires_at=now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
        tenant_db.add(session_row)
        log_tenant_audit(
            tenant_db,
            tenant_id=tenant.id,
            module_name="auth",
            entity_type="user_session",
            entity_id=user.id,
            action="LOGIN",
            actor_user_id=user.id,
            request=request,
        )
        tenant_db.commit()

        return success_response(
            {
                "access_token": access_token,
                "refresh_token": raw_refresh,
                "token_type": "bearer",
                "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
                "tenant": {"id": tenant.id, "slug": tenant.slug, "name": tenant.name},
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "full_name": user.full_name,
                    "default_company_id": user.default_company_id,
                    "mfa_enabled": user.mfa_enabled,
                },
            },
            request,
        )
    finally:
        reset_tenant_context(token)


@router.post("/refresh")
def refresh_tokens(
    body: RefreshRequest,
    request: Request,
    platform_db: Session = Depends(get_platform_db),
    tenant_db: Session = Depends(get_tenant_db),
):
    tenant = platform_db.scalar(select(Tenant).where(Tenant.slug == body.tenant_slug.lower().strip()))
    if not tenant or tenant.status not in ("TRIAL", "ACTIVE"):
        raise AppError("AUTH_INVALID_TOKEN", "Invalid refresh session.", status_code=401)

    token = set_tenant_context(TenantContext(tenant_id=tenant.id, isolation_mode=tenant.isolation_mode))
    try:
        now = utcnow()
        token_hash = hash_token(body.refresh_token)
        existing = tenant_db.scalar(select(UserSession).where(UserSession.refresh_token_hash == token_hash))
        if not existing:
            raise AppError("AUTH_INVALID_TOKEN", "Refresh token not recognised.", status_code=401)

        # Reuse detection: if already revoked, revoke entire token family
        if existing.revoked_at is not None:
            family_sessions = list(
                tenant_db.scalars(select(UserSession).where(UserSession.token_family_id == existing.token_family_id))
            )
            for s in family_sessions:
                if s.revoked_at is None:
                    s.revoked_at = now
            log_tenant_audit(
                tenant_db,
                tenant_id=tenant.id,
                module_name="auth",
                entity_type="user_session",
                entity_id=existing.token_family_id,
                action="REFRESH_REUSE_FAMILY_REVOKED",
                actor_user_id=existing.user_id,
                request=request,
            )
            tenant_db.commit()
            raise AppError("AUTH_TOKEN_REUSE", "Refresh token reuse detected. Session family revoked.", status_code=401)

        if existing.expires_at <= now:
            raise AppError("AUTH_TOKEN_EXPIRED", "Refresh token has expired.", status_code=401)

        existing.revoked_at = now
        settings = get_settings()
        new_raw_refresh = generate_refresh_token()
        rotated = UserSession(
            tenant_id=tenant.id,
            user_id=existing.user_id,
            token_family_id=existing.token_family_id,
            refresh_token_hash=hash_token(new_raw_refresh),
            ip_address=request.client.host if request.client else None,
            user_agent=(request.headers.get("user-agent") or "")[:300],
            expires_at=now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
        tenant_db.add(rotated)
        tenant_db.commit()

        new_access = create_access_token(subject=str(existing.user_id), realm="tenant", tenant_id=tenant.id)
        return success_response(
            {
                "access_token": new_access,
                "refresh_token": new_raw_refresh,
                "token_type": "bearer",
                "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            },
            request,
        )
    finally:
        reset_tenant_context(token)


@router.post("/logout")
def logout(
    body: RefreshRequest,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(get_current_tenant_user),
    tenant_db: Session = Depends(get_tenant_db),
):
    token_hash = hash_token(body.refresh_token)
    sess = tenant_db.scalar(select(UserSession).where(UserSession.refresh_token_hash == token_hash))
    if sess and sess.user_id == auth.user.id and sess.revoked_at is None:
        sess.revoked_at = utcnow()
        tenant_db.commit()
    return success_response({"logged_out": True}, request)


@router.get("/me")
def get_me(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(get_current_tenant_user),
    tenant_db: Session = Depends(get_tenant_db),
):
    companies = []
    if auth.authorised_company_ids:
        rows = tenant_db.scalars(
            select(Company).where(Company.id.in_(auth.authorised_company_ids), Company.is_active == True)  # noqa: E712
        )
        companies = [
            {
                "id": c.id,
                "code": c.code,
                "legal_name": c.legal_name,
                "trade_name": c.trade_name,
                "base_currency": c.base_currency,
            }
            for c in rows
        ]
    return success_response(
        {
            "user": {
                "id": auth.user.id,
                "email": auth.user.email,
                "full_name": auth.user.full_name,
                "mfa_enabled": auth.user.mfa_enabled,
                "default_company_id": auth.user.default_company_id,
            },
            "tenant": {
                "id": auth.tenant.id,
                "slug": auth.tenant.slug,
                "name": auth.tenant.name,
                "status": auth.tenant.status,
                "isolation_mode": auth.tenant.isolation_mode,
            },
            "active_company_id": auth.company_id,
            "companies": companies,
            "permissions": sorted(auth.permissions),
        },
        request,
    )


@router.post("/mfa/setup")
def setup_mfa(
    request: Request,
    auth: AuthenticatedTenantUser = Depends(get_current_tenant_user),
    tenant_db: Session = Depends(get_tenant_db),
):
    secret = generate_totp_secret()
    auth.user.mfa_secret_enc = encrypt_secret(secret)
    tenant_db.commit()
    return success_response(
        {
            "secret": secret,
            "provisioning_uri": totp_provisioning_uri(secret, auth.user.email),
        },
        request,
    )


@router.post("/mfa/enable")
def enable_mfa(
    body: MfaVerifyRequest,
    request: Request,
    auth: AuthenticatedTenantUser = Depends(get_current_tenant_user),
    tenant_db: Session = Depends(get_tenant_db),
):
    if not auth.user.mfa_secret_enc:
        raise AppError("MFA_NOT_INITIALIZED", "Run MFA setup before enabling.", status_code=400)
    secret = decrypt_secret(auth.user.mfa_secret_enc)
    if not verify_totp_code(secret, body.totp_code):
        raise AppError("MFA_INVALID", "Invalid TOTP verification code.", status_code=400)
    auth.user.mfa_enabled = True
    log_tenant_audit(
        tenant_db,
        tenant_id=auth.tenant.id,
        module_name="auth",
        entity_type="user",
        entity_id=auth.user.id,
        action="MFA_ENABLED",
        actor_user_id=auth.user.id,
        request=request,
    )
    tenant_db.commit()
    return success_response({"mfa_enabled": True}, request)
