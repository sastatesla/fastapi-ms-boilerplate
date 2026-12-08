import asyncio
import signal

import structlog
import uvicorn

from app.api.app import create_fastapi_app
from app.core.config import get_settings
from app.core.container import build_container
from app.core.logging import configure_logging
from app.system.grpc.server import create_grpc_server

logger = structlog.get_logger(__name__)


async def run() -> None:
    """Run FastAPI (HTTP), gRPC Server, and Redis Streams Event Worker concurrently."""
    settings = get_settings()
    configure_logging(log_level=settings.log_level, log_json=settings.log_json)

    container = build_container(settings)
    fastapi_app = create_fastapi_app(container, settings)

    uvicorn_server = uvicorn.Server(
        uvicorn.Config(
            app=fastapi_app,
            host=settings.http_host,
            port=settings.http_port,
            log_config=None,  # Use structlog instead of uvicorn's default logger
        )
    )
    grpc_server = await create_grpc_server(
        item_service=container.item_service,
        host=settings.grpc_host,
        port=settings.grpc_port,
    )

    await grpc_server.start()
    logger.info(
        "microservice_started",
        http=f"http://{settings.http_host}:{settings.http_port}",
        grpc=f"{settings.grpc_host}:{settings.grpc_port}",
    )

    worker_task = asyncio.create_task(
        container.broker.consume(container.item_service.handle_item_created_event),
        name="event-worker",
    )
    http_task = asyncio.create_task(uvicorn_server.serve(), name="http-server")

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop_event.set)

    try:
        # Stop if a shutdown signal arrives or if the HTTP server exits unexpectedly.
        await asyncio.wait(
            [asyncio.create_task(stop_event.wait()), http_task],
            return_when=asyncio.FIRST_COMPLETED,
        )
    finally:
        logger.info("microservice_shutting_down")
        uvicorn_server.should_exit = True
        worker_task.cancel()
        await asyncio.gather(worker_task, http_task, return_exceptions=True)
        await grpc_server.stop(grace=5)
        await container.close()
        logger.info("microservice_stopped")


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
