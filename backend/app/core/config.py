from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "RSR TECH ERP"
    APP_ENV: str = "development"
    APP_DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # Exclusive persistent database: MySQL 8.4 LTS
    MYSQL_HOST: str = "127.0.0.1"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = "rsr_erp_app"
    MYSQL_PASSWORD: str = "RsrAppPass84!"
    MYSQL_PLATFORM_DB: str = "rsr_platform_db"
    MYSQL_TENANT_SHARED_DB: str = "rsr_erp_shared"

    # Redis (ephemeral cache & Celery queue only)
    REDIS_URL: str = "redis://127.0.0.1:6379/0"

    # Security & JWT
    JWT_SECRET_KEY: str = "dev-only-change-me-in-production-rsr-tech-erp-2026"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 14
    APP_ENCRYPTION_KEY: str = "dev-encryption-key-change-in-production-32b"

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def platform_database_url(self) -> str:
        return (
            f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_PLATFORM_DB}?charset=utf8mb4"
        )

    @property
    def tenant_shared_database_url(self) -> str:
        return (
            f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_TENANT_SHARED_DB}?charset=utf8mb4"
        )

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    if s.APP_ENV.lower() == "production":
        if "change-me" in s.JWT_SECRET_KEY.lower() or len(s.JWT_SECRET_KEY) < 32:
            raise RuntimeError("Production requires a strong 32+ char JWT_SECRET_KEY via environment variable.")
        if "change-in-production" in s.APP_ENCRYPTION_KEY.lower() or len(s.APP_ENCRYPTION_KEY) < 32:
            raise RuntimeError("Production requires a strong 32+ char APP_ENCRYPTION_KEY via environment variable.")
        if s.MYSQL_PASSWORD in ("", "RsrAppPass84!", "CHANGE_ME_STRONG_MYSQL_APP_PASSWORD"):
            raise RuntimeError("Production requires a non-default MYSQL_PASSWORD via environment variable.")
    return s
