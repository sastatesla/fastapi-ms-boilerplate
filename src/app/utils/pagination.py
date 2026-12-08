from dataclasses import dataclass
from math import ceil


@dataclass(frozen=True, slots=True)
class PaginationParams:
    """Validated page/limit parameters for list endpoints."""

    page: int = 1
    limit: int = 20

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.limit


@dataclass(frozen=True, slots=True)
class PageResult[T]:
    """Generic paginated slice returned by services."""

    items: list[T]
    total: int
    page: int
    limit: int
    total_pages: int


def paginate[T](all_items: list[T], params: PaginationParams) -> PageResult[T]:
    """Slice an in-memory collection into a consistent PageResult."""
    total = len(all_items)
    total_pages = max(1, ceil(total / params.limit))
    start = params.offset
    end = start + params.limit
    return PageResult(
        items=all_items[start:end],
        total=total,
        page=params.page,
        limit=params.limit,
        total_pages=total_pages,
    )
