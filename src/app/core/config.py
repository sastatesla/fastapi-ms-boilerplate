from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """12-factor typed settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Application
    app_name: str = "python-ms-boilerplate"
    app_env: str = "local"
    log_level: str = "INFO"
    log_json: bool = False

    # HTTP (FastAPI)
    http_host: str = "0.0.0.0"
    http_port: int = 8000
    cors_origins: list[str] = ["*"]
    api_auth_token: str = "dev-secret-token"  # Override in production!

    # gRPC Server & Client
    grpc_host: str = "0.0.0.0"
    grpc_port: int = 50051
    # Points to self by default so the external-item demo works out of the box.
    external_grpc_target: str = "localhost:50051"
    grpc_client_timeout_seconds: float = 5.0

    # Redis (Cache & Storage)
    redis_url: str = "redis://localhost:6379/0"
    redis_cache_ttl_seconds: int = 300

    # Message Broker (Redis Streams)
    event_stream_name: str = "domain.events"
    event_consumer_group: str = "python-ms-boilerplate-group"
    event_consumer_name: str = "worker-1"


@lru_cache
def get_settings() -> Settings:
    """Cache settings so .env is parsed once per process."""
    return Settings()
