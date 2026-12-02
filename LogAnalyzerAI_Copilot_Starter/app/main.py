"""Punto de entrada ASGI: `uvicorn app.main:app --host 127.0.0.1`."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.account_limits import AccountBodyLimitMiddleware
from app.api.accounts import AuthLimiter, require_access
from app.api.accounts import router as accounts_router
from app.api.analyses import router as analyses_router
from app.api.exception_handlers import register_error_handling
from app.api.libraries import router as libraries_router
from app.api.preview import router as preview_router
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.core.openapi import configure_openapi
from app.db.accounts import AccountStore
from app.db.engine import create_sqlite_engine
from app.db.repository import SQLitePersistenceGateway
from app.security.accounts import hash_password, new_session_token

API_PREFIX = "/api/v1"


def create_app(settings: Settings | None = None) -> FastAPI:
    configured = settings or get_settings()
    configure_logging(configured.app_log_level)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        engine = create_sqlite_engine(configured.database_url)
        application.state.persistence = SQLitePersistenceGateway(engine)
        application.state.database_engine = engine
        application.state.accounts = AccountStore(engine)
        application.state.auth_limiter = AuthLimiter()
        application.state.dummy_password_hash = (
            hash_password(new_session_token()) if configured.auth_enabled else ""
        )
        try:
            yield
        finally:
            engine.dispose()

    app = FastAPI(
        title="LogAnalyzer AI",
        version="0.1.0",
        lifespan=lifespan,
        summary="Análisis local y determinista de logs con diagnóstico IA bajo demanda",
        swagger_ui_parameters={
            "defaultModelsExpandDepth": 1,
            "docExpansion": "list",
            "displayRequestDuration": True,
            "filter": True,
            "persistAuthorization": True,
            "tryItOutEnabled": True,
        },
    )
    app.state.settings = configured
    register_error_handling(app)
    app.add_middleware(AccountBodyLimitMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(configured.frontend_origins),
        allow_methods=["GET", "POST", "PUT", "DELETE"]
        if configured.auth_enabled
        else ["GET", "POST", "DELETE"],
        allow_headers=["Content-Type", "X-CSRF-Token"]
        if configured.auth_enabled
        else ["Content-Type"],
        expose_headers=["X-Request-ID", "Location", "Content-Disposition"],
        allow_credentials=configured.auth_enabled,
    )
    app.include_router(preview_router, dependencies=[Depends(require_access)])
    app.include_router(analyses_router, prefix=API_PREFIX, dependencies=[Depends(require_access)])
    app.include_router(accounts_router, prefix=API_PREFIX)
    app.include_router(libraries_router, prefix=API_PREFIX)
    configure_openapi(app, auth_enabled=configured.auth_enabled)

    return app


app = create_app()
