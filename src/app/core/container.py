from dataclasses import dataclass

from redis.asyncio import Redis

from app.core.config import Settings
from app.services.item_service import ItemService
from app.system.broker.redis_streams import RedisStreamsBroker
from app.system.grpc.client import GrpcItemClient
from app.system.redis.cache import RedisCache
from app.system.redis.client import create_redis_client
from app.system.redis.repo import RedisItemRepo


@dataclass(slots=True)
class AppContainer:
    """Shared dependency container used by FastAPI, gRPC server, and Event Worker."""

    settings: Settings
    redis_client: Redis
    cache: RedisCache
    broker: RedisStreamsBroker
    grpc_client: GrpcItemClient
    item_service: ItemService

    async def close(self) -> None:
        await self.grpc_client.close()
        await self.redis_client.aclose()


def build_container(settings: Settings) -> AppContainer:
    """Composition root: wire concrete system/ adapters into services/."""
    redis_client = create_redis_client(settings.redis_url)
    cache = RedisCache(redis_client, default_ttl_seconds=settings.redis_cache_ttl_seconds)
    repo = RedisItemRepo(redis_client)
    broker = RedisStreamsBroker(
        client=redis_client,
        stream_name=settings.event_stream_name,
        consumer_group=settings.event_consumer_group,
        consumer_name=settings.event_consumer_name,
    )
    grpc_client = GrpcItemClient(
        target=settings.external_grpc_target,
        timeout_seconds=settings.grpc_client_timeout_seconds,
    )
    item_service = ItemService(
        repo=repo,
        cache=cache,
        event_publisher=broker,
        external_client=grpc_client,
        cache_ttl_seconds=settings.redis_cache_ttl_seconds,
    )
    return AppContainer(
        settings=settings,
        redis_client=redis_client,
        cache=cache,
        broker=broker,
        grpc_client=grpc_client,
        item_service=item_service,
    )
