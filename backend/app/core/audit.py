from typing import Any, Optional
from fastapi import Request
from sqlalchemy.orm import Session
from app.modules.administration.models import AuditLog
from app.modules.platform_console.models import PlatformAuditLog


def log_tenant_audit(
    db: Session,
    tenant_id: int,
    module_name: str,
    entity_type: str,
    entity_id: Any,
    action: str,
    actor_user_id: Optional[int] = None,
    company_id: Optional[int] = None,
    before_json: Optional[Any] = None,
    after_json: Optional[Any] = None,
    request: Optional[Request] = None,
    actor_type: str = "TENANT_USER",
) -> None:
    entry = AuditLog(
        tenant_id=tenant_id,
        company_id=company_id,
        actor_user_id=actor_user_id,
        actor_type=actor_type,
        module_name=module_name,
        entity_type=entity_type,
        entity_id=str(entity_id),
        action=action,
        before_json=before_json,
        after_json=after_json,
        ip_address=request.client.host if request and request.client else None,
        request_id=getattr(request.state, "request_id", None) if request else None,
    )
    db.add(entry)


def log_platform_audit(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: Any = None,
    platform_user_id: Optional[int] = None,
    target_tenant_id: Optional[int] = None,
    details_json: Optional[Any] = None,
    request: Optional[Request] = None,
) -> None:
    entry = PlatformAuditLog(
        platform_user_id=platform_user_id,
        target_tenant_id=target_tenant_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        details_json=details_json,
        ip_address=request.client.host if request and request.client else None,
    )
    db.add(entry)
