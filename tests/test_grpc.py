import socket

import pytest

from app.core.exceptions import NotFoundError
from app.services.item_service import ItemService
from app.system.grpc.client import GrpcItemClient
from app.system.grpc.server import create_grpc_server


async def test_grpc_server_and_client_roundtrip(item_service: ItemService) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    server = await create_grpc_server(item_service=item_service, host="127.0.0.1", port=port)
    await server.start()
    client = GrpcItemClient(target=f"127.0.0.1:{port}", timeout_seconds=3.0)

    try:
        created = await item_service.create_item("gRPC Gadget", "Fast RPC", 7500)
        fetched = await client.fetch_item(created.id)
        assert fetched.id == created.id
        assert fetched.sku == created.sku
        assert fetched.name == "gRPC Gadget"

        with pytest.raises(NotFoundError):
            await client.fetch_item("non-existent-id")
    finally:
        await client.close()
        await server.stop(grace=1)
