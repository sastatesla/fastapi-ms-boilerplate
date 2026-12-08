.PHONY: install proto lint format typecheck test run docker-up docker-down

install:
	uv sync

proto:
	uv run python -m grpc_tools.protoc \
		-I protos \
		--python_out=src/app/system/grpc/generated \
		--grpc_python_out=src/app/system/grpc/generated \
		protos/item/v1/item.proto
	@# Fix relative import in generated grpc stub and ensure package __init__.py files exist
	uv run python -c "from pathlib import Path; base = Path('src/app/system/grpc/generated'); (base / 'item/__init__.py').touch(); (base / 'item/v1/__init__.py').touch(); p = base / 'item/v1/item_pb2_grpc.py'; p.write_text(p.read_text().replace('from item.v1 import item_pb2', 'from app.system.grpc.generated.item.v1 import item_pb2'))"

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff check --fix .
	uv run ruff format .

typecheck:
	uv run mypy src tests

test:
	uv run pytest -v

run:
	uv run python -m app.main

docker-up:
	docker compose up --build

docker-down:
	docker compose down -v
