from redis.asyncio import Redis


class RedisCache:
    """CacheProtocol adapter backed by Redis."""

    def __init__(self, client: Redis, default_ttl_seconds: int = 300) -> None:
        self._client = client
        self._default_ttl = default_ttl_seconds

    async def get(self, key: str) -> str | None:
        result = await self._client.get(key)
        return str(result) if result is not None else None

    async def set(self, key: str, value: str, ttl_seconds: int | None = None) -> None:
        ttl = ttl_seconds if ttl_seconds is not None else self._default_ttl
        await self._client.set(key, value, ex=ttl)

    async def delete(self, key: str) -> None:
        await self._client.delete(key)

    async def ping(self) -> bool:
        return bool(await self._client.ping())
