import asyncio
from dataclasses import asdict
from typing import Any, cast

import structlog
from redis.asyncio import Redis
from redis.exceptions import ResponseError

from app.core.interfaces import EventHandler
from app.data.models import DomainEvent

logger = structlog.get_logger(__name__)


class RedisStreamsBroker:
    """EventPublisherProtocol + EventConsumerProtocol backed by Redis Streams."""

    def __init__(
        self,
        client: Redis,
        stream_name: str,
        consumer_group: str,
        consumer_name: str,
    ) -> None:
        self._client = client
        self._stream = stream_name
        self._group = consumer_group
        self._consumer = consumer_name

    async def publish(self, event: DomainEvent) -> str:
        fields: dict[Any, Any] = {key: str(value) for key, value in asdict(event).items()}
        fields["event_type"] = event.event_type
        message_id = str(await self._client.xadd(self._stream, fields))
        logger.debug(
            "published_event",
            stream=self._stream,
            event_type=event.event_type,
            message_id=message_id,
        )
        return message_id

    async def ensure_group(self) -> None:
        try:
            await self._client.xgroup_create(self._stream, self._group, id="0", mkstream=True)
        except ResponseError as exc:
            # BUSYGROUP means the consumer group already exists — safe to ignore.
            if "BUSYGROUP" not in str(exc):
                raise

    async def consume(self, handler: EventHandler) -> None:
        """Continuously read from the consumer group and acknowledge processed messages."""
        await self.ensure_group()
        logger.info(
            "event_worker_started",
            stream=self._stream,
            group=self._group,
            consumer=self._consumer,
        )

        while True:
            try:
                entries = cast(
                    list[tuple[str, list[tuple[str, dict[str, str]]]]],
                    await self._client.xreadgroup(
                        groupname=self._group,
                        consumername=self._consumer,
                        streams={self._stream: ">"},
                        count=10,
                        block=2000,
                    ),
                )
                for _stream_name, messages in entries:
                    for message_id, fields in messages:
                        event_type = fields.get("event_type", "")
                        await handler(event_type, fields)
                        await self._client.xack(self._stream, self._group, message_id)
            except asyncio.CancelledError:
                logger.info("event_worker_stopped")
                raise
            except Exception:
                logger.exception("event_worker_error")
                await asyncio.sleep(1.0)
