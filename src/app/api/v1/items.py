from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_item_service
from app.data.data_project import project_item, project_item_page
from app.data.schemas import (
    ApiResponse,
    CreateItemRequest,
    DeleteResponse,
    ItemResponse,
    PaginatedItemsResponse,
)
from app.services.item_service import ItemService
from app.utils.pagination import PaginationParams
from app.utils.responses import ok

router = APIRouter(prefix="/items", tags=["Items"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=ApiResponse[ItemResponse],
)
async def create_item(
    body: CreateItemRequest,
    service: Annotated[ItemService, Depends(get_item_service)],
) -> ApiResponse[ItemResponse]:
    item = await service.create_item(
        name=body.name,
        description=body.description,
        price_cents=body.price_cents,
    )
    return ok(project_item(item), message="Item created")


@router.get(
    "",
    response_model=ApiResponse[PaginatedItemsResponse],
)
async def list_items(
    service: Annotated[ItemService, Depends(get_item_service)],
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ApiResponse[PaginatedItemsResponse]:
    result = await service.list_items(PaginationParams(page=page, limit=limit))
    return ok(project_item_page(result))


@router.get(
    "/external/{item_id}",
    response_model=ApiResponse[ItemResponse],
)
async def fetch_external_item(
    item_id: str,
    service: Annotated[ItemService, Depends(get_item_service)],
) -> ApiResponse[ItemResponse]:
    """Example endpoint calling a downstream microservice over gRPC."""
    item = await service.fetch_external_item(item_id)
    return ok(project_item(item))


@router.get(
    "/{item_id}",
    response_model=ApiResponse[ItemResponse],
)
async def get_item(
    item_id: str,
    service: Annotated[ItemService, Depends(get_item_service)],
) -> ApiResponse[ItemResponse]:
    item = await service.get_item(item_id)
    return ok(project_item(item))


@router.delete(
    "/{item_id}",
    response_model=ApiResponse[DeleteResponse],
)
async def delete_item(
    item_id: str,
    service: Annotated[ItemService, Depends(get_item_service)],
) -> ApiResponse[DeleteResponse]:
    await service.delete_item(item_id)
    return ok(DeleteResponse(id=item_id, deleted=True), message="Item deleted")
