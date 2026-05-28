import asyncio
import sys
import uuid
from contextlib import asynccontextmanager

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import get_settings
from app.core.logging import get_logger, request_id_var, setup_logging

settings = get_settings()
setup_logging(settings.log_level)

logger = get_logger(__name__)


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        request_id_var.set(req_id)
        response = await call_next(request)
        response.headers["X-Request-ID"] = req_id
        return response


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown: initialize and clean up the cron scheduler."""
    logger.info("Starting UTP backend", log_level=settings.log_level)
    from app.core.scheduler import CronScheduler
    scheduler = CronScheduler()
    await scheduler.start()
    yield
    await scheduler.stop()
    logger.info("UTP backend stopped")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Unified Test Platform",
        description="接口 & UI 自动化测试平台",
        version="0.1.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestIDMiddleware)

    from app.api.deps import CookieAuthMiddleware
    app.add_middleware(CookieAuthMiddleware)

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.status_code, "data": None, "message": exc.detail},
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled exception", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={"code": 500, "data": None, "message": "Internal server error"},
        )

    # Register domain exception handlers (from Service layer)
    from app.api.exception_handlers import (
        auth_error_handler,
        conflict_handler,
        forbidden_handler,
        not_found_handler,
    )
    from app.core.exceptions import AuthError, ConflictError, ForbiddenError, NotFoundError
    app.add_exception_handler(NotFoundError, not_found_handler)
    app.add_exception_handler(ConflictError, conflict_handler)
    app.add_exception_handler(AuthError, auth_error_handler)
    app.add_exception_handler(ForbiddenError, forbidden_handler)

    from app.api.auth import router as auth_router
    app.include_router(auth_router)
    from app.api.admin import router as admin_router
    app.include_router(admin_router)
    from app.api.projects import project_router, projects_router
    app.include_router(projects_router)
    app.include_router(project_router)
    from app.api.audit_logs import router as audit_logs_router
    app.include_router(audit_logs_router)
    from app.api.cases import router as cases_router
    app.include_router(cases_router)
    from app.api.collections import router as collections_router
    app.include_router(collections_router)
    from app.api.data_files import router as data_files_router
    app.include_router(data_files_router)
    from app.api.dashboard import router as dashboard_router
    app.include_router(dashboard_router)
    from app.api.env_vars import router as env_vars_router
    app.include_router(env_vars_router)
    from app.api.executions import router as executions_router
    app.include_router(executions_router)
    from app.api.plans import router as plans_router
    app.include_router(plans_router)
    from app.api.recorder import router as recorder_router
    app.include_router(recorder_router)
    from app.api.reports import router as reports_router
    app.include_router(reports_router)

    # Mount static files for Allure reports
    from pathlib import Path

    from fastapi.staticfiles import StaticFiles
    reports_root = Path(settings.allure_report_dir)
    reports_root.mkdir(parents=True, exist_ok=True)
    app.mount(
        "/api/v1/reports-static",
        StaticFiles(directory=str(reports_root)),
        name="reports-static",
    )

    return app


app = create_app()
