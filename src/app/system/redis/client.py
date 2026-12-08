from redis.asyncio import Redis


def create_redis_client(redis_url: str) -> Redis:
    """Create a pooled async Redis client."""
    return Redis.from_url(redis_url, decode_responses=True)
