from datetime import datetime

import grpc

from app.core.exceptions import ExternalServiceError, NotFoundError
from app.data.models import Item
from app.system.grpc.generated.item.v1 import item_pb2, item_pb2_grpc


class GrpcItemClient:
    """Outbound gRPC client implementing ExternalItemClientProtocol."""

    def __init__(self, target: str, timeout_seconds: float = 5.0) -> None:
        self._target = target
        self._timeout = timeout_seconds
        self._channel: grpc.aio.Channel | None = None

    def _get_stub(self) -> item_pb2_grpc.ItemServiceStub:
        if self._channel is None:
            self._channel = grpc.aio.insecure_channel(self._target)
        return item_pb2_grpc.ItemServiceStub(self._channel)

    async def fetch_item(self, item_id: str) -> Item:
        stub = self._get_stub()
        try:
            response = await stub.GetItem(
                item_pb2.GetItemRequest(id=item_id),
                timeout=self._timeout,
            )
        except grpc.aio.AioRpcError as exc:
            if exc.code() == grpc.StatusCode.NOT_FOUND:
                raise NotFoundError(f"External item '{item_id}' was not found.") from exc
            raise ExternalServiceError(
                f"gRPC call to '{self._target}' failed: {exc.code().name}"
            ) from exc

        pb = response.item
        return Item(
            id=pb.id,
            sku=pb.sku,
            name=pb.name,
            description=pb.description,
            price_cents=pb.price_cents,
            created_at=datetime.fromisoformat(pb.created_at),
        )

    async def close(self) -> None:
        if self._channel is not None:
            await self._channel.close()
            self._channel = None
