import secrets

from fastapi import Header, Request

from app.core.config import Settings, get_settings
from app.core.container import AppContainer
from app.core.exceptions import UnauthorizedError
from app.core.interfaces import CacheProtocol
from app.services.item_service import ItemService


def get_container(request: Request) -> AppContainer:
    """Retrieve the shared AppContainer attached to FastAPI app.state."""
    container: AppContainer = request.app.state.container
    return container


def get_item_service(request: Request) -> ItemService:
    return get_container(request).item_service


def get_cache(request: Request) -> CacheProtocol:
    return get_container(request).cache


async def require_auth(
    authorization: str | None = Header(default=None),
) -> str:
    """Bearer token guard (replaces Express authMiddleware via FastAPI Depends)."""
    settings: Settings = get_settings()
    if not authorization or not authorization.startswith("Bearer "):
        raise UnauthorizedError("Missing or malformed Authorization header.")

    token = authorization.removeprefix("Bearer ").strip()
    if not secrets.compare_digest(token, settings.api_auth_token):
        raise UnauthorizedError("Invalid authentication token.")
    return token
