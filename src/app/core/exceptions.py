class AppError(Exception):
    """Base error for all application/domain failures."""


class NotFoundError(AppError):
    """Raised when a requested resource does not exist."""


class ValidationError(AppError):
    """Raised when business invariants are violated."""


class UnauthorizedError(AppError):
    """Raised when authentication credentials are missing or invalid."""


class ExternalServiceError(AppError):
    """Raised when a downstream gRPC/HTTP microservice call fails."""
