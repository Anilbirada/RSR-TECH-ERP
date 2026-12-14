from dataclasses import dataclass
from typing import Callable, Optional, Set
import jwt
from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.database import get_platform_db, get_tenant_db
from app.core.responses import AppError
from app.core.security import decode_access_token
from app.core.tenant import TenantContext, reset_tenant_context, set_tenant_context
from app.modules.administration.models import Permission, RolePermission, User, UserRole
from app.modules.organisation.models import Company
from app.modules.platform_console.models import PlatformUser, Tenant

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AuthenticatedTenantUser:
    user: User
    tenant: Tenant
    company_id: Optional[int]
    permissions: Set[str]
    authorised_company_ids: Set[int]
    has_tenant_wide_role: bool


async def get_current_tenant_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    x_company_id: Optional[int] = Header(default=None, alias="X-Company-Id"),
    platform_db: Session = Depends(get_platform_db),
    tenant_db: Session = Depends(get_tenant_db),
):
    if not credentials or not credentials.credentials:
        raise AppError("AUTH_REQUIRED", "Authentication credentials were not provided.", status_code=401)

    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.PyJWTError:
        raise AppError("AUTH_INVALID_TOKEN", "Invalid or expired access token.", status_code=401)

    if payload.get("realm") != "tenant":
        raise AppError("AUTH_WRONG_REALM", "Tenant authentication token required.", status_code=403)

    tenant_id = payload.get("tid")
    user_id = int(payload["sub"])
    if not tenant_id:
        raise AppError("AUTH_INVALID_TOKEN", "Missing tenant claim.", status_code=401)

    tenant = platform_db.get(Tenant, int(tenant_id))
    if not tenant or tenant.status not in ("TRIAL", "ACTIVE"):
        raise AppError("TENANT_INACTIVE", "Tenant account is suspended or inactive.", status_code=403)

    token = set_tenant_context(TenantContext(tenant_id=tenant.id, company_id=x_company_id, isolation_mode=tenant.isolation_mode))
    try:
        user = tenant_db.scalar(select(User).where(User.id == user_id))
        if not user or not user.is_active:
            raise AppError("AUTH_USER_INACTIVE", "User account is inactive or not found.", status_code=401)

        user_roles = list(tenant_db.scalars(select(UserRole).where(UserRole.user_id == user.id)))
        has_tenant_wide = any(ur.scope_type == "TENANT" for ur in user_roles)

        if has_tenant_wide:
            all_companies = list(tenant_db.scalars(select(Company.id).where(Company.is_active == True)))  # noqa: E712
            authorised_companies = set(all_companies)
        else:
            authorised_companies = {ur.company_id for ur in user_roles if ur.company_id is not None}

        active_company_id = x_company_id if x_company_id is not None else user.default_company_id
        if x_company_id is not None and not has_tenant_wide and x_company_id not in authorised_companies:
            raise AppError("COMPANY_ACCESS_DENIED", "You are not authorised to access the requested company.", status_code=403)

        # Collect effective permissions for active scope
        applicable_role_ids = [
            ur.role_id
            for ur in user_roles
            if ur.scope_type == "TENANT"
            or (active_company_id is not None and ur.company_id == active_company_id)
            or active_company_id is None
        ]
        perms: Set[str] = set()
        if applicable_role_ids:
            perm_rows = tenant_db.scalars(
                select(Permission.code)
                .join(RolePermission, RolePermission.permission_id == Permission.id)
                .where(RolePermission.role_id.in_(applicable_role_ids))
            )
            perms = set(perm_rows)

        yield AuthenticatedTenantUser(
            user=user,
            tenant=tenant,
            company_id=active_company_id,
            permissions=perms,
            authorised_company_ids=authorised_companies,
            has_tenant_wide_role=has_tenant_wide,
        )
    finally:
        reset_tenant_context(token)


def require_permission(permission_code: str, require_company: bool = False) -> Callable:
    def _checker(auth: AuthenticatedTenantUser = Depends(get_current_tenant_user)) -> AuthenticatedTenantUser:
        if "*" not in auth.permissions and permission_code not in auth.permissions:
            raise AppError(
                "PERMISSION_DENIED",
                f"Missing required permission: {permission_code}",
                status_code=403,
            )
        if require_company and auth.company_id is None:
            raise AppError("COMPANY_HEADER_REQUIRED", "Active company context (X-Company-Id) is required.", status_code=400)
        return auth

    return _checker


def get_current_platform_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    platform_db: Session = Depends(get_platform_db),
) -> PlatformUser:
    if not credentials or not credentials.credentials:
        raise AppError("AUTH_REQUIRED", "Platform authentication credentials were not provided.", status_code=401)
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.PyJWTError:
        raise AppError("AUTH_INVALID_TOKEN", "Invalid or expired platform token.", status_code=401)

    if payload.get("realm") != "platform":
        raise AppError("PLATFORM_ACCESS_DENIED", "Platform Console administrator access required.", status_code=403)

    puser = platform_db.get(PlatformUser, int(payload["sub"]))
    if not puser or not puser.is_active:
        raise AppError("AUTH_USER_INACTIVE", "Platform administrator account is inactive.", status_code=401)
    return puser
