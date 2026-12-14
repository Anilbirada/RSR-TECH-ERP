from datetime import datetime, timezone
from typing import Any, Generator
from sqlalchemy import BigInteger, DateTime, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker, with_loader_criteria
from app.core.config import get_settings
from app.core.tenant import get_tenant_context


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class PlatformBase(DeclarativeBase):
    """Base for rsr_platform_db (Platform Control Plane)."""
    pass


class TenantBase(DeclarativeBase):
    """Base for rsr_erp_shared / rsr_erp_t_<slug> (Tenant Data Plane)."""
    pass


class TenantMixin:
    """Enforces mandatory tenant_id on all tenant-scoped ERP/CRM tables."""
    tenant_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(6), default=utcnow, onupdate=utcnow, nullable=False)


settings = get_settings()

platform_engine = create_engine(
    settings.platform_database_url,
    pool_pre_ping=True,
    pool_recycle=1800,
    pool_size=10,
    max_overflow=20,
    future=True,
)

tenant_shared_engine = create_engine(
    settings.tenant_shared_database_url,
    pool_pre_ping=True,
    pool_recycle=1800,
    pool_size=20,
    max_overflow=30,
    future=True,
)

PlatformSessionLocal = sessionmaker(bind=platform_engine, autocommit=False, autoflush=False, expire_on_commit=False)
TenantSessionLocal = sessionmaker(bind=tenant_shared_engine, autocommit=False, autoflush=False, expire_on_commit=False)


# Layer 3 Tenant Isolation: Mandatory ORM query guard on all TenantMixin models
@event.listens_for(Session, "do_orm_execute")
def _enforce_tenant_isolation_on_query(execute_state: Any) -> None:
    if not (execute_state.is_select or execute_state.is_update or execute_state.is_delete):
        return
    if execute_state.execution_options.get("skip_tenant_filter", False):
        return

    # Only apply to statements involving TenantMixin models
    mappers = getattr(execute_state, "all_mappers", None) or []
    involves_tenant_model = any(issubclass(m.class_, TenantMixin) for m in mappers)
    if not involves_tenant_model:
        return

    ctx = get_tenant_context()
    if ctx is None:
        raise RuntimeError("TenantContextMissingError: Attempted tenant query without active TenantContext.")
    if ctx.bypass_tenant_filter:
        return

    if execute_state.is_select:
        tid = ctx.tenant_id
        execute_state.statement = execute_state.statement.options(
            with_loader_criteria(
                TenantMixin,
                lambda cls: cls.tenant_id == tid,
                include_aliases=True,
            )
        )


@event.listens_for(Session, "before_flush")
def _stamp_tenant_id_on_insert(session: Session, flush_context: Any, instances: Any) -> None:
    ctx = get_tenant_context()
    for obj in session.new:
        if isinstance(obj, TenantMixin):
            if ctx is None and obj.tenant_id is None:
                raise RuntimeError("TenantContextMissingError: Cannot insert TenantMixin without tenant_id.")
            if obj.tenant_id is None and ctx is not None:
                obj.tenant_id = ctx.tenant_id
            elif ctx is not None and not ctx.bypass_tenant_filter and obj.tenant_id != ctx.tenant_id:
                raise RuntimeError("CrossTenantWriteBlocked: Attempted write with mismatched tenant_id.")


def get_platform_db() -> Generator[Session, None, None]:
    db = PlatformSessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_tenant_db() -> Generator[Session, None, None]:
    db = TenantSessionLocal()
    try:
        yield db
    finally:
        db.close()
