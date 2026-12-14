import uuid
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from app.core.config import get_settings
from app.core.database import platform_engine, tenant_shared_engine
from app.core.responses import AppError, error_response, success_response
from app.modules.administration.router import router as admin_router
from app.modules.auth.router import router as auth_router
from app.modules.crm.router import router as crm_router
from app.modules.finance.router import router as finance_router
from app.modules.hr_payroll.router import router as hr_router
from app.modules.inventory.router import router as inventory_router
from app.modules.manufacturing.router import router as manufacturing_router
from app.modules.organisation.router import router as org_router
from app.modules.platform_console.router import platform_router, public_router
from app.modules.procurement.router import router as procurement_router
from app.modules.projects.router import router as projects_router
from app.modules.reporting.router import router as reporting_router
from app.modules.sales.router import router as sales_router
from app.modules.search.router import router as search_router


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="RSR TECH ERP API",
        version="0.2.0-month2",
        description="Enterprise ERP + CRM + Multi-Tenant SaaS Platform (MySQL 8.4 LTS)",
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
        docs_url=f"{settings.API_V1_PREFIX}/docs",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def attach_request_id(request: Request, call_next):
        request.state.request_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
        response = await call_next(request)
        response.headers["X-Request-Id"] = request.state.request_id
        return response

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError):
        return error_response(exc, request)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError):
        details = [{"field": ".".join(str(x) for x in err["loc"]), "reason": err["msg"]} for err in exc.errors()]
        return error_response(
            AppError("VALIDATION_ERROR", "Request validation failed.", status_code=422, details=details),
            request,
        )

    @app.get("/health/live", tags=["Health"])
    def health_live(request: Request):
        return success_response({"status": "alive", "service": settings.APP_NAME}, request)

    @app.get("/health/ready", tags=["Health"])
    def health_ready(request: Request):
        try:
            with platform_engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            with tenant_shared_engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return success_response({"status": "ready", "database": "MySQL 8.4 LTS"}, request)
        except Exception as exc:
            return JSONResponse(
                status_code=503,
                content={"success": False, "error": {"code": "DB_UNAVAILABLE", "message": str(exc)}},
            )

    prefix = settings.API_V1_PREFIX
    app.include_router(public_router, prefix=prefix)
    app.include_router(platform_router, prefix=prefix)
    app.include_router(auth_router, prefix=prefix)
    app.include_router(org_router, prefix=prefix)
    app.include_router(admin_router, prefix=prefix)
    app.include_router(finance_router, prefix=prefix)
    app.include_router(inventory_router, prefix=prefix)
    app.include_router(procurement_router, prefix=prefix)
    app.include_router(crm_router, prefix=prefix)
    app.include_router(sales_router, prefix=prefix)
    app.include_router(search_router, prefix=prefix)
    app.include_router(hr_router, prefix=prefix)
    app.include_router(manufacturing_router, prefix=prefix)
    app.include_router(projects_router, prefix=prefix)
    app.include_router(reporting_router, prefix=prefix)

    return app


app = create_app()
