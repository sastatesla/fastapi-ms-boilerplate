import pytest

from app.core.exceptions import NotFoundError, ValidationError
from app.data.models import Item, ItemCreatedEvent
from app.services.item_service import ItemService
from app.utils.pagination import PaginationParams
from tests.conftest import (
    FakeExternalItemClient,
    InMemoryCache,
    InMemoryEventPublisher,
    InMemoryItemRepo,
)


async def test_create_item_persists_caches_and_publishes_event(
    item_service: ItemService,
    repo: InMemoryItemRepo,
    cache: InMemoryCache,
    publisher: InMemoryEventPublisher,
) -> None:
    item = await item_service.create_item(
        name="Mechanical Keyboard",
        description="Tactile switches",
        price_cents=12900,
    )

    assert item.sku.startswith("SKU-")
    assert await repo.get_by_id(item.id) is not None
    assert await cache.get(f"item:{item.id}") is not None
    assert len(publisher.events) == 1
    assert isinstance(publisher.events[0], ItemCreatedEvent)


async def test_create_item_rejects_invalid_input(item_service: ItemService) -> None:
    with pytest.raises(ValidationError):
        await item_service.create_item(name="   ", description="", price_cents=100)

    with pytest.raises(ValidationError):
        await item_service.create_item(name="Valid", description="", price_cents=-1)


async def test_get_item_uses_cache_aside(
    item_service: ItemService,
    repo: InMemoryItemRepo,
    cache: InMemoryCache,
) -> None:
    stored = Item.create(name="Monitor", description="4K", price_cents=49900)
    await repo.save(stored)

    # First read populates cache from repo
    fetched = await item_service.get_item(stored.id)
    assert fetched.id == stored.id
    assert f"item:{stored.id}" in cache.store

    # Second read hits cache even if removed from repo
    await repo.delete(stored.id)
    cached_fetch = await item_service.get_item(stored.id)
    assert cached_fetch.name == "Monitor"


async def test_get_item_not_found(item_service: ItemService) -> None:
    with pytest.raises(NotFoundError):
        await item_service.get_item("does-not-exist")


async def test_list_and_delete_items(item_service: ItemService) -> None:
    first = await item_service.create_item("Item A", "", 100)
    await item_service.create_item("Item B", "", 200)

    page = await item_service.list_items(PaginationParams(page=1, limit=10))
    assert page.total == 2

    assert await item_service.delete_item(first.id) is True
    with pytest.raises(NotFoundError):
        await item_service.get_item(first.id)


async def test_fetch_external_item(
    item_service: ItemService,
    external_client: FakeExternalItemClient,
) -> None:
    ext = Item.create("External Mouse", "Wireless", 5000)
    external_client.items[ext.id] = ext

    fetched = await item_service.fetch_external_item(ext.id)
    assert fetched.id == ext.id
