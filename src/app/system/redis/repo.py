import json
from datetime import datetime

from redis.asyncio import Redis

from app.data.models import Item


class RedisItemRepo:
    """ItemRepoProtocol adapter storing items in Redis hashes (swap easily for Postgres)."""

    _HASH_KEY = "items:store"

    def __init__(self, client: Redis) -> None:
        self._client = client

    async def save(self, item: Item) -> None:
        payload = json.dumps(
            {
                "id": item.id,
                "sku": item.sku,
                "name": item.name,
                "description": item.description,
                "price_cents": item.price_cents,
                "internal_notes": item.internal_notes,
                "created_at": item.created_at.isoformat(),
            }
        )
        await self._client.hset(self._HASH_KEY, item.id, payload)

    async def get_by_id(self, item_id: str) -> Item | None:
        raw = await self._client.hget(self._HASH_KEY, item_id)
        if raw is None:
            return None
        return self._to_entity(str(raw))

    async def list_all(self) -> list[Item]:
        raw_map = await self._client.hgetall(self._HASH_KEY)
        items = [self._to_entity(str(raw)) for raw in raw_map.values()]
        items.sort(key=lambda item: item.created_at, reverse=True)
        return items

    async def delete(self, item_id: str) -> bool:
        removed = await self._client.hdel(self._HASH_KEY, item_id)
        return int(removed) > 0

    @staticmethod
    def _to_entity(raw: str) -> Item:
        data = json.loads(raw)
        return Item(
            id=data["id"],
            sku=data["sku"],
            name=data["name"],
            description=data["description"],
            price_cents=data["price_cents"],
            internal_notes=data.get("internal_notes", ""),
            created_at=datetime.fromisoformat(data["created_at"]),
        )
