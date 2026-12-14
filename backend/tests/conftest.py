import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from app.core.config import get_settings
from app.core.database import PlatformBase, TenantBase, get_platform_db, get_tenant_db
from app.main import create_app


@pytest.fixture(scope="session")
def mysql_engines():
    """Connects strictly to MySQL 8.4 LTS test databases (no SQLite fallback permitted)."""
    settings = get_settings()
    plat_url = (
        f"mysql+pymysql://{settings.MYSQL_USER}:{settings.MYSQL_PASSWORD}"
        f"@{settings.MYSQL_HOST}:{settings.MYSQL_PORT}/rsr_platform_test?charset=utf8mb4"
    )
    tenant_url = (
        f"mysql+pymysql://{settings.MYSQL_USER}:{settings.MYSQL_PASSWORD}"
        f"@{settings.MYSQL_HOST}:{settings.MYSQL_PORT}/rsr_erp_test?charset=utf8mb4"
    )
    p_eng = create_engine(plat_url, pool_pre_ping=True, future=True)
    t_eng = create_engine(tenant_url, pool_pre_ping=True, future=True)

    try:
        with p_eng.connect() as c:
            c.execute(text("SELECT 1"))
        with t_eng.connect() as c:
            c.execute(text("SELECT 1"))
    except Exception as exc:
        pytest.fail(
            f"MySQL 8.4 LTS test database is unreachable ({exc}). "
            "Start Docker Compose (infra/docker-compose.yml) to run MySQL 8.4 tests. "
            "SQLite/alternative DBs are strictly prohibited by PART 7."
        )

    PlatformBase.metadata.drop_all(bind=p_eng)
    TenantBase.metadata.drop_all(bind=t_eng)
    PlatformBase.metadata.create_all(bind=p_eng)
    TenantBase.metadata.create_all(bind=t_eng)
    yield p_eng, t_eng
    p_eng.dispose()
    t_eng.dispose()


@pytest.fixture()
def client(mysql_engines):
    p_eng, t_eng = mysql_engines
    PlatSession = sessionmaker(bind=p_eng, autocommit=False, autoflush=False, expire_on_commit=False)
    TenSession = sessionmaker(bind=t_eng, autocommit=False, autoflush=False, expire_on_commit=False)

    app = create_app()

    def override_platform_db():
        db = PlatSession()
        try:
            yield db
        finally:
            db.close()

    def override_tenant_db():
        db = TenSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_platform_db] = override_platform_db
    app.dependency_overrides[get_tenant_db] = override_tenant_db
    with TestClient(app) as tc:
        yield tc, PlatSession, TenSession
