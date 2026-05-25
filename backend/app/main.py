import asyncio
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings

settings = get_settings()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Unified Test Platform",
        description="接口 & UI 自动化测试平台",
        version="0.1.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.status_code, "data": None, "message": exc.detail},
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        import logging
        logging.exception("Unhandled exception")
        return JSONResponse(
            status_code=500,
            content={"code": 500, "data": None, "message": "Internal server error"},
        )

    from app.api.auth import router as auth_router
    app.include_router(auth_router)
    from app.api.projects import project_router, projects_router
    app.include_router(projects_router)
    app.include_router(project_router)
    from app.api.cases import router as cases_router
    app.include_router(cases_router)
    from app.api.recorder import router as recorder_router
    app.include_router(recorder_router)

    return app


app = create_app()
