.PHONY: install dev test lint format

install:
	cd backend && python -m pip install -e ".[dev]"
	cd frontend && npm ci

dev:
	cd backend && uvicorn app.main:app --reload

test:
	cd backend && pytest
	cd frontend && npm test -- --run

lint:
	cd backend && ruff check . && mypy app
	cd frontend && npm run lint

format:
	cd backend && ruff format . && ruff check --fix .
	cd frontend && npm run format

