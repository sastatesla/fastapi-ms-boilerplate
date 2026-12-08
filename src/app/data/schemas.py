from datetime import datetime

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    code: str
    request_id: str | None = None


class ApiResponse[T](BaseModel):
    """Consistent JSON envelope returned by all HTTP endpoints."""

    success: bool = True
    message: str = "Success"
    data: T | None = None
    error: ErrorDetail | None = None


class CreateItemRequest(BaseModel):
    """Validated HTTP input payload for creating an Item."""

    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=500)
    price_cents: int = Field(ge=0)


class ItemResponse(BaseModel):
    """Public Item projection (excludes internal DB-only fields)."""

    id: str
    sku: str
    name: str
    description: str
    price_cents: int
    created_at: datetime


class PaginatedItemsResponse(BaseModel):
    items: list[ItemResponse]
    total: int
    page: int
    limit: int
    total_pages: int


class DeleteResponse(BaseModel):
    id: str
    deleted: bool
