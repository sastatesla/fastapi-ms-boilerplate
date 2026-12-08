import grpc
from grpc_health.v1 import health, health_pb2, health_pb2_grpc
from grpc_reflection.v1alpha import reflection

from app.services.item_service import ItemService
from app.system.grpc.generated.item.v1 import item_pb2, item_pb2_grpc
from app.system.grpc.interceptors import RequestLoggingInterceptor


class ItemServicer(item_pb2_grpc.ItemServiceServicer):  # type: ignore[misc]
    """Inbound gRPC controller delegating directly to ItemService."""

    def __init__(self, item_service: ItemService) -> None:
        self._service = item_service

    async def CreateItem(
        self,
        request: item_pb2.CreateItemRequest,
        context: grpc.aio.ServicerContext,
    ) -> item_pb2.CreateItemResponse:
        item = await self._service.create_item(
            name=request.name,
            description=request.description,
            price_cents=request.price_cents,
        )
        return item_pb2.CreateItemResponse(
            item=item_pb2.Item(
                id=item.id,
                sku=item.sku,
                name=item.name,
                description=item.description,
                price_cents=item.price_cents,
                created_at=item.created_at.isoformat(),
            )
        )

    async def GetItem(
        self,
        request: item_pb2.GetItemRequest,
        context: grpc.aio.ServicerContext,
    ) -> item_pb2.GetItemResponse:
        item = await self._service.get_item(request.id)
        return item_pb2.GetItemResponse(
            item=item_pb2.Item(
                id=item.id,
                sku=item.sku,
                name=item.name,
                description=item.description,
                price_cents=item.price_cents,
                created_at=item.created_at.isoformat(),
            )
        )


async def create_grpc_server(item_service: ItemService, host: str, port: int) -> grpc.aio.Server:
    """Create and configure the async gRPC server with health checks and reflection."""
    server = grpc.aio.server(interceptors=[RequestLoggingInterceptor()])

    item_pb2_grpc.add_ItemServiceServicer_to_server(ItemServicer(item_service), server)

    # Standard gRPC health check for Kubernetes / load balancers.
    health_servicer = health.aio.HealthServicer()
    health_pb2_grpc.add_HealthServicer_to_server(health_servicer, server)
    await health_servicer.set("", health_pb2.HealthCheckResponse.SERVING)

    # Server reflection lets tools like `grpcurl` inspect services without local .proto files.
    service_names = (
        item_pb2.DESCRIPTOR.services_by_name["ItemService"].full_name,
        health_pb2.DESCRIPTOR.services_by_name["Health"].full_name,
        reflection.SERVICE_NAME,
    )
    reflection.enable_server_reflection(service_names, server)

    server.add_insecure_port(f"{host}:{port}")
    return server
