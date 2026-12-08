import pytest

from app.core.exceptions import NotFoundError
from app.data.models import DomainEvent, Item
from app.services.item_service import ItemService


class InMemoryItemRepo:
    """In-memory fake satisfying ItemRepoProtocol (LSP)."""

    def __init__(self) -> None:
        self.items: dict[str, Item] = {}

    async def save(self, item: Item) -> None:
        self.items[item.id] = item

    async def get_by_id(self, item_id: str) -> Item | None:
        return self.items.get(item_id)

    async def list_all(self) -> list[Item]:
        return sorted(self.items.values(), key=lambda i: i.created_at, reverse=True)

    async def delete(self, item_id: str) -> bool:
        return self.items.pop(item_id, None) is not None


class InMemoryCache:
    """In-memory fake satisfying CacheProtocol (LSP)."""

    def __init__(self) -> None:
        self.store: dict[str, str] = {}
        self.healthy: bool = True

    async def get(self, key: str) -> str | None:
        return self.store.get(key)

    async def set(self, key: str, value: str, ttl_seconds: int | None = None) -> None:
        self.store[key] = value

    async def delete(self, key: str) -> None:
        self.store.pop(key, None)

    async def ping(self) -> bool:
        return self.healthy


class InMemoryEventPublisher:
    """In-memory fake satisfying EventPublisherProtocol (LSP)."""

    def __init__(self) -> None:
        self.events: list[DomainEvent] = []

    async def publish(self, event: DomainEvent) -> str:
        self.events.append(event)
        return f"msg-{len(self.events)}"


class FakeExternalItemClient:
    """In-memory fake satisfying ExternalItemClientProtocol (LSP)."""

    def __init__(self) -> None:
        self.items: dict[str, Item] = {}

    async def fetch_item(self, item_id: str) -> Item:
        item = self.items.get(item_id)
        if item is None:
            raise NotFoundError(f"External item '{item_id}' was not found.")
        return item


@pytest.fixture
def repo() -> InMemoryItemRepo:
    return InMemoryItemRepo()


@pytest.fixture
def cache() -> InMemoryCache:
    return InMemoryCache()


@pytest.fixture
def publisher() -> InMemoryEventPublisher:
    return InMemoryEventPublisher()


@pytest.fixture
def external_client() -> FakeExternalItemClient:
    return FakeExternalItemClient()


@pytest.fixture
def item_service(
    repo: InMemoryItemRepo,
    cache: InMemoryCache,
    publisher: InMemoryEventPublisher,
    external_client: FakeExternalItemClient,
) -> ItemService:
    return ItemService(
        repo=repo,
        cache=cache,
        event_publisher=publisher,
        external_client=external_client,
    )
