from app.data.schemas import ApiResponse, ErrorDetail


def ok[T](data: T, message: str = "Success") -> ApiResponse[T]:
    """Build a standard success response envelope."""
    return ApiResponse(success=True, message=message, data=data, error=None)


def fail(
    message: str,
    code: str = "INTERNAL_ERROR",
    request_id: str | None = None,
) -> ApiResponse[None]:
    """Build a standard error response envelope."""
    return ApiResponse(
        success=False,
        message=message,
        data=None,
        error=ErrorDetail(code=code, request_id=request_id),
    )
