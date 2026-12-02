# Rizz.ai API

FastAPI backend for the Rizz.ai talent and recruitment platform.

## Run locally

From this directory, configure `.env` using `.env.example`, then run:

```sh
uv sync
uv run alembic upgrade head
uv run python -m scripts.bootstrap_org --code ACME --name "Acme Industrial" --admin-name "Initial Administrator" --admin-email admin@example.com
uv run uvicorn app.main:app --reload
```

The bootstrap command prompts for the initial password. API documentation is served at `/docs`; detailed setup is in the repository [README](../README.md).

## Checks

```sh
uv run pytest
uv run ruff check app/api app/schemas.py app/models/security.py app/models/__init__.py app/db/dependencies.py app/core/config.py app/main.py scripts tests migrations/versions/20261120_01_security_foundation.py
uv run alembic upgrade head --sql
```
