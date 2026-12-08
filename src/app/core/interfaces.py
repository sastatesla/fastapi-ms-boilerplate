from collections.abc import Awaitable, Callable
from typing import Protocol

from app.data.models import DomainEvent, Item


class ItemRepoProtocol(Protocol):
    """Storage contract for Items (ISP: only persistence operations)."""

    async def save(self, item: Item) -> None: ...

    async def get_by_id(self, item_id: str) -> Item | None: ...

    async def list_all(self) -> list[Item]: ...

    async def delete(self, item_id: str) -> bool: ...


class CacheProtocol(Protocol):
    """Key-value cache contract backed by Redis or an in-memory fake."""

    async def get(self, key: str) -> str | None: ...

    async def set(self, key: str, value: str, ttl_seconds: int | None = None) -> None: ...

    async def delete(self, key: str) -> None: ...

    async def ping(self) -> bool: ...


class EventPublisherProtocol(Protocol):
    """Outbound message broker contract for publishing domain events."""

    async def publish(self, event: DomainEvent) -> str: ...


EventHandler = Callable[[str, dict[str, str]], Awaitable[None]]


class EventConsumerProtocol(Protocol):
    """Inbound message broker contract for consuming domain events."""

    async def consume(self, handler: EventHandler) -> None: ...


class ExternalItemClientProtocol(Protocol):
    """Contract for calling a downstream/peer microservice over gRPC."""

    async def fetch_item(self, item_id: str) -> Item: ...
