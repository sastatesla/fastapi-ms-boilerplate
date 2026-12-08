import json
from datetime import datetime

import structlog

from app.core.exceptions import NotFoundError
from app.core.interfaces import (
    CacheProtocol,
    EventPublisherProtocol,
    ExternalItemClientProtocol,
    ItemRepoProtocol,
)
from app.data.models import Item, ItemCreatedEvent
from app.utils.pagination import PageResult, PaginationParams, paginate

logger = structlog.get_logger(__name__)


class ItemService:
    """Core Item business logic. Depends only on Protocol interfaces (DIP)."""

    def __init__(
        self,
        repo: ItemRepoProtocol,
        cache: CacheProtocol,
        event_publisher: EventPublisherProtocol,
        external_client: ExternalItemClientProtocol,
        cache_ttl_seconds: int = 300,
    ) -> None:
        self._repo = repo
        self._cache = cache
        self._event_publisher = event_publisher
        self._external_client = external_client
        self._cache_ttl_seconds = cache_ttl_seconds

    async def create_item(self, name: str, description: str, price_cents: int) -> Item:
        item = Item.create(name=name, description=description, price_cents=price_cents)
        await self._repo.save(item)
        await self._warm_cache(item)

        await self._event_publisher.publish(
            ItemCreatedEvent(
                item_id=item.id,
                sku=item.sku,
                name=item.name,
                price_cents=item.price_cents,
            )
        )
        return item

    async def get_item(self, item_id: str) -> Item:
        cache_key = f"item:{item_id}"
        cached = await self._cache.get(cache_key)
        if cached is not None:
            return self._deserialize(cached)

        item = await self._repo.get_by_id(item_id)
        if item is None:
            raise NotFoundError(f"Item '{item_id}' was not found.")

        await self._warm_cache(item)
        return item

    async def list_items(self, pagination: PaginationParams) -> PageResult[Item]:
        all_items = await self._repo.list_all()
        return paginate(all_items, pagination)

    async def delete_item(self, item_id: str) -> bool:
        deleted = await self._repo.delete(item_id)
        if not deleted:
            raise NotFoundError(f"Item '{item_id}' was not found.")
        await self._cache.delete(f"item:{item_id}")
        return True

    async def fetch_external_item(self, item_id: str) -> Item:
        """Fetch an item from a peer microservice over gRPC."""
        return await self._external_client.fetch_item(item_id)

    async def handle_item_created_event(self, event_type: str, payload: dict[str, str]) -> None:
        """Async consumer handler invoked when an ItemCreatedEvent arrives from the broker."""
        if event_type != "ItemCreatedEvent":
            return
        logger.info(
            "handled_item_created_event",
            item_id=payload.get("item_id"),
            sku=payload.get("sku"),
            name=payload.get("name"),
        )

    async def _warm_cache(self, item: Item) -> None:
        await self._cache.set(
            f"item:{item.id}",
            json.dumps(
                {
                    "id": item.id,
                    "sku": item.sku,
                    "name": item.name,
                    "description": item.description,
                    "price_cents": item.price_cents,
                    "created_at": item.created_at.isoformat(),
                }
            ),
            ttl_seconds=self._cache_ttl_seconds,
        )

    @staticmethod
    def _deserialize(raw: str) -> Item:
        payload = json.loads(raw)
        return Item(
            id=payload["id"],
            sku=payload.get("sku", ""),
            name=payload["name"],
            description=payload["description"],
            price_cents=payload["price_cents"],
            created_at=datetime.fromisoformat(payload["created_at"]),
        )
