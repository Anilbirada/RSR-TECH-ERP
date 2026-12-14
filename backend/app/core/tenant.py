from contextvars import ContextVar, Token
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class TenantContext:
    tenant_id: int
    company_id: Optional[int] = None
    isolation_mode: str = "SHARED_DB"
    bypass_tenant_filter: bool = False


_tenant_ctx_var: ContextVar[Optional[TenantContext]] = ContextVar("rsr_tenant_ctx", default=None)


def set_tenant_context(ctx: Optional[TenantContext]) -> Token:
    return _tenant_ctx_var.set(ctx)


def reset_tenant_context(token: Token) -> None:
    try:
        _tenant_ctx_var.reset(token)
    except ValueError:
        _tenant_ctx_var.set(None)


def get_tenant_context() -> Optional[TenantContext]:
    return _tenant_ctx_var.get()


def require_tenant_context() -> TenantContext:
    ctx = _tenant_ctx_var.get()
    if ctx is None:
        raise RuntimeError("TenantContext is missing; refusing unscoped tenant database access.")
    return ctx
