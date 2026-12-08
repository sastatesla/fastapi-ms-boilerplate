from typing import Annotated

import structlog
from fastapi import Depends, FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.api.deps import get_cache
from app.api.middleware import register_middlewares
from app.api.v1.router import v1_router
from app.core.config import Settings
from app.core.container import AppContainer
from app.core.exceptions import (
    AppError,
    ExternalServiceError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)
from app.core.interfaces import CacheProtocol
from app.utils.responses import fail

logger = structlog.get_logger(__name__)

_ERROR_STATUS_MAP: dict[type[AppError], tuple[int, str]] = {
    NotFoundError: (status.HTTP_404_NOT_FOUND, "NOT_FOUND"),
    ValidationError: (status.HTTP_422_UNPROCESSABLE_CONTENT, "VALIDATION_ERROR"),
    UnauthorizedError: (status.HTTP_401_UNAUTHORIZED, "UNAUTHORIZED"),
    ExternalServiceError: (status.HTTP_502_BAD_GATEWAY, "EXTERNAL_SERVICE_ERROR"),
}


def create_fastapi_app(container: AppContainer, settings: Settings) -> FastAPI:
    """Build the FastAPI app with middlewares, error handlers, probes, and v1 routes."""
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )
    app.state.container = container

    register_middlewares(app, settings)
    _register_exception_handlers(app)
    _register_health_routes(app)
    app.include_router(v1_router)

    return app


def _register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        status_code, code = _ERROR_STATUS_MAP.get(
            type(exc), (status.HTTP_400_BAD_REQUEST, "APP_ERROR")
        )
        request_id = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=status_code,
            content=fail(str(exc), code=code, request_id=request_id).model_dump(),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        request_id = getattr(request.state, "request_id", None)
        logger.exception("http_unhandled_error", exc_info=exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=fail(
                "An unexpected error occurred.",
                code="INTERNAL_ERROR",
                request_id=request_id,
            ).model_dump(),
        )


def _register_health_routes(app: FastAPI) -> None:
    @app.get("/health/live", tags=["Health"])
    async def liveness() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/ready", tags=["Health"])
    async def readiness(cache: Annotated[CacheProtocol, Depends(get_cache)]) -> JSONResponse:
        redis_ok = await cache.ping()
        status_code = status.HTTP_200_OK if redis_ok else status.HTTP_503_SERVICE_UNAVAILABLE
        return JSONResponse(
            status_code=status_code,
            content={"status": "ready" if redis_ok else "degraded", "redis": redis_ok},
        )
