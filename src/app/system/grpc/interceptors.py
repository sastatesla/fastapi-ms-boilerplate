from collections.abc import Awaitable, Callable
from time import perf_counter
from typing import Any
from uuid import uuid4

import grpc
import structlog

from app.core.exceptions import (
    ExternalServiceError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)

logger = structlog.get_logger(__name__)

_ERROR_TO_STATUS: dict[type[Exception], grpc.StatusCode] = {
    NotFoundError: grpc.StatusCode.NOT_FOUND,
    ValidationError: grpc.StatusCode.INVALID_ARGUMENT,
    UnauthorizedError: grpc.StatusCode.UNAUTHENTICATED,
    ExternalServiceError: grpc.StatusCode.UNAVAILABLE,
}


class RequestLoggingInterceptor(grpc.aio.ServerInterceptor):  # type: ignore[misc]
    """Binds x-request-id, logs RPC timings, and maps domain exceptions to gRPC status codes."""

    async def intercept_service(
        self,
        continuation: Callable[[grpc.HandlerCallDetails], Awaitable[grpc.RpcMethodHandler]],
        handler_call_details: grpc.HandlerCallDetails,
    ) -> grpc.RpcMethodHandler:
        handler = await continuation(handler_call_details)
        if handler is None or handler.unary_unary is None:
            return handler

        orig_unary = handler.unary_unary
        method = handler_call_details.method

        async def wrapped_unary(request: Any, context: grpc.aio.ServicerContext) -> Any:
            metadata = dict(context.invocation_metadata() or [])
            request_id = str(metadata.get("x-request-id") or uuid4())
            structlog.contextvars.clear_contextvars()
            structlog.contextvars.bind_contextvars(request_id=request_id, grpc_method=method)

            start = perf_counter()
            try:
                response = await orig_unary(request, context)
                duration_ms = round((perf_counter() - start) * 1000, 2)
                logger.info("grpc_request_completed", duration_ms=duration_ms)
                return response
            except Exception as exc:
                status_code = _ERROR_TO_STATUS.get(type(exc))
                if status_code is not None:
                    await context.abort(status_code, str(exc))
                logger.exception("grpc_unhandled_error")
                await context.abort(grpc.StatusCode.INTERNAL, "Internal server error")

        return grpc.unary_unary_rpc_method_handler(
            wrapped_unary,
            request_deserializer=handler.request_deserializer,
            response_serializer=handler.response_serializer,
        )
