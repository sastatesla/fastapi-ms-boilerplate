# Python Microservice Boilerplate

A production-ready **Python 3.13** microservice boilerplate designed for fast project bootstrapping. It combines:

- **FastAPI (`api/`)** — Versioned REST API (`/api/v1`), Swagger/OpenAPI docs (`/docs`), Pydantic validation, security/XSS headers, request-ID logging, Bearer auth, and Kubernetes health probes (`/health/live`, `/health/ready`).
- **gRPC Server & Client (`system/grpc/`)** — Async `grpc.aio` server (with health checking & reflection) for incoming RPCs **and** a reusable `GrpcItemClient` for calling peer microservices.
- **Redis (`system/redis/`)** — Async connection pool (`redis[hiredis]`) powering cache-aside caching and item storage.
- **Event-Driven Broker (`system/broker/`)** — Redis Streams producer & consumer-group worker (`XREADGROUP` + `XACK`) for asynchronous domain events.

---

## Architecture: Inside vs. Outside (Clean / Hexagonal + SOLID)

The codebase separates **business logic (Inside)** from **frameworks and I/O (Outside)**:

```mermaid
flowchart LR
    API["api/v1/ (FastAPI HTTP)"] --> Services["services/ (Business Logic)"]
    gRPCServer["system/grpc/ (gRPC Server)"] --> Services
    Broker["system/broker/ (Redis Streams)"] --> Services
    Services --> Core["core/interfaces.py (Protocols)"]
    Services --> Utils["utils/ (generators, pagination, responses)"]
    Services --> Data["data/ (models, schemas, data_project)"]
    Redis["system/redis/ (Cache & Repo)"] -. implements .-> Core
    Broker -. implements .-> Core
    gRPCClient["system/grpc/client.py (gRPC Client)"] -. implements .-> Core
```

### Node.js / TypeScript Mental Model
| Python Module | Node.js / TypeScript Equivalent | Responsibility |
| :--- | :--- | :--- |
| `src/app/core/interfaces.py` | TypeScript `interface`s | `Protocol` contracts (`CacheProtocol`, `ItemRepoProtocol`, `EventPublisherProtocol`, `ExternalItemClientProtocol`) |
| `src/app/core/container.py` | `container.ts` / NestJS Module | Wires concrete `system/` adapters into `services/` once at startup |
| `src/app/data/models.py` | DB Entities / Domain Models | Immutable `Item` entity & `DomainEvent` dataclasses |
| `src/app/data/schemas.py` | `zod` / `class-validator` DTOs | `CreateItemRequest`, `ItemResponse`, `ApiResponse[T]` |
| `src/app/data/data_project.py` | Serializer / Mapper | Controls which DB/model fields are exposed to clients (strips `internal_notes`) |
| `src/app/services/` | `services/*.service.ts` | Transport-agnostic business logic (zero FastAPI/gRPC/Redis imports) |
| `src/app/utils/` | `utils/` | Stateless helpers (`generate_otp`, `generate_code("SKU")`, `paginate`, `ok`, `fail`) |
| `src/app/api/` | `routes/` + `middleware/` | FastAPI HTTP routes (`/api/v1`), `Depends()` auth, security headers & global error handler |
| `src/app/system/` | `adapters/` (`grpc/`, `redis/`, `broker/`) | External I/O: gRPC server/client, Redis cache/repo, Redis Streams consumer/producer |

### SOLID Principles Applied
- **S (Single Responsibility):** `api/` handles HTTP, `system/grpc/` handles RPC, `services/` handles business rules, `system/redis/` handles Redis.
- **O (Open/Closed):** Add `api/v2/` or swap Redis Streams for Kafka without modifying `services/` or `data/`.
- **L (Liskov Substitution):** In-memory fakes in `tests/conftest.py` and real Redis/gRPC adapters satisfy the exact same `Protocol` contracts.
- **I (Interface Segregation):** Focused protocols (`CacheProtocol`, `EventPublisherProtocol`) instead of monolithic client interfaces.
- **D (Dependency Inversion):** `services/` depends on `core/interfaces.py`, never on `system/`.

---

## Quick Start

### Option 1: Run with Docker Compose (Recommended)
Starts both **Redis 7** and the **Python microservice** (HTTP on `:8000`, gRPC on `:50051`):

```bash
cp .env.example .env
make docker-up
```

### Option 2: Run Locally with `uv`
Requires Python 3.13+, [`uv`](https://docs.astral.sh/uv/), and a running Redis instance (`redis://localhost:6379/0`):

```bash
cp .env.example .env
make install   # Install dependencies into .venv
make proto     # Compile protos/item/v1/item.proto -> system/grpc/generated/
make run       # Starts FastAPI (:8000) + gRPC Server (:50051) + Event Worker
```

---

## Trying It Out

- **Swagger / OpenAPI Docs:** Open `http://localhost:8000/docs`
- **Health Probes:**
  ```bash
  curl http://localhost:8000/health/live
  curl http://localhost:8000/health/ready
  ```
- **Create an Item (HTTP → Redis + Cache + Redis Streams Event):**
  ```bash
  curl -X POST http://localhost:8000/api/v1/items \
    -H "Authorization: Bearer dev-secret-token" \
    -H "Content-Type: application/json" \
    -d '{"name": "Mechanical Keyboard", "description": "Tactile switches", "price_cents": 12900}'
  ```
- **Fetch via gRPC Client Endpoint (HTTP → `GrpcItemClient` → gRPC Server):**
  ```bash
  curl http://localhost:8000/api/v1/items/external/<ITEM_ID> \
    -H "Authorization: Bearer dev-secret-token"
  ```
- **Call gRPC Server Directly (e.g., with `grpcurl`):**
  ```bash
  grpcurl -plaintext -d '{"name":"Mouse","description":"Wireless","price_cents":4900}' \
    localhost:50051 item.v1.ItemService/CreateItem
  ```

---

## Quality Gates & Testing

```bash
make lint       # Ruff lint + format check
make typecheck  # Strict mypy type checking
make test       # Pytest (unit tests, FastAPI routes, gRPC server & client)
```
