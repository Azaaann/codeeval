.PHONY: dev migrate seed test lint export

dev:
	docker compose up --build

migrate:
	uv run alembic upgrade head

seed:
	uv run python scripts/seed.py

test:
	uv run pytest tests/ -v --cov=backend

lint:
	uv run ruff check backend/

export:
	curl localhost:8000/api/v1/dataset/export -o dataset.jsonl
