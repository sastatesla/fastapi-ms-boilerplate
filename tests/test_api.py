from collections.abc import AsyncIterator
from types import SimpleNamespace
from typing import cast

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.app import create_fastapi_app
from app.core.config import Settings
from app.core.container import AppContainer
from app.data.models import Item
from app.services.item_service import ItemService
from tests.conftest import InMemoryCache, InMemoryItemRepo

AUTH_HEADERS = {"Authorization": "Bearer dev-secret-token"}


@pytest.fixture
async def client(item_service: ItemService, cache: InMemoryCache) -> AsyncIterator[AsyncClient]:
    settings = Settings()
    fake_container = cast(
        AppContainer,
        SimpleNamespace(item_service=item_service, cache=cache),
    )
    app = create_fastapi_app(fake_container, settings)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as async_client:
        yield async_client


async def test_health_endpoints_are_public(client: AsyncClient) -> None:
    live = await client.get("/health/live")
    assert live.status_code == 200
    assert live.json() == {"status": "ok"}

    ready = await client.get("/health/ready")
    assert ready.status_code == 200
    assert ready.json() == {"status": "ready", "redis": True}


async def test_security_and_request_id_headers(client: AsyncClient) -> None:
    resp = await client.get("/health/live", headers={"X-Request-ID": "req-123"})
    assert resp.headers["X-Request-ID"] == "req-123"
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"


async def test_v1_routes_require_auth(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/items")
    assert resp.status_code == 401
    body = resp.json()
    assert body["success"] is False
    assert body["error"]["code"] == "UNAUTHORIZED"


async def test_create_get_list_delete_item_and_projection(
    client: AsyncClient,
    repo: InMemoryItemRepo,
) -> None:
    # Seed an item with internal_notes directly to verify data_project.py strips it.
    seeded = Item.create("Secret Laptop", "Pro", 199900, internal_notes="cost=1200")
    await repo.save(seeded)

    get_resp = await client.get(f"/api/v1/items/{seeded.id}", headers=AUTH_HEADERS)
    assert get_resp.status_code == 200
    data = get_resp.json()["data"]
    assert data["id"] == seeded.id
    assert "internal_notes" not in data

    # Create via HTTP POST
    create_resp = await client.post(
        "/api/v1/items",
        headers=AUTH_HEADERS,
        json={"name": "Desk Mat", "description": "Wool", "price_cents": 3500},
    )
    assert create_resp.status_code == 201
    created_id = create_resp.json()["data"]["id"]

    # List
    list_resp = await client.get("/api/v1/items?page=1&limit=10", headers=AUTH_HEADERS)
    assert list_resp.status_code == 200
    assert list_resp.json()["data"]["total"] == 2

    # Delete
    del_resp = await client.delete(f"/api/v1/items/{created_id}", headers=AUTH_HEADERS)
    assert del_resp.status_code == 200
    assert del_resp.json()["data"]["deleted"] is True

    # Verify 404 envelope after deletion
    missing_resp = await client.get(f"/api/v1/items/{created_id}", headers=AUTH_HEADERS)
    assert missing_resp.status_code == 404
    assert missing_resp.json()["error"]["code"] == "NOT_FOUND"
