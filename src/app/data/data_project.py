from app.data.models import Item
from app.data.schemas import ItemResponse, PaginatedItemsResponse
from app.utils.pagination import PageResult


def project_item(item: Item) -> ItemResponse:
    """Control exactly which DB/model fields are exposed to API clients."""
    return ItemResponse(
        id=item.id,
        sku=item.sku,
        name=item.name,
        description=item.description,
        price_cents=item.price_cents,
        created_at=item.created_at,
    )


def project_item_page(page_result: PageResult[Item]) -> PaginatedItemsResponse:
    """Project a paginated slice of Item models into public ItemResponse DTOs."""
    return PaginatedItemsResponse(
        items=[project_item(item) for item in page_result.items],
        total=page_result.total,
        page=page_result.page,
        limit=page_result.limit,
        total_pages=page_result.total_pages,
    )
