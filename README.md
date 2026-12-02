# Rizz.ai

Rizz.ai is an early enterprise talent and recruitment platform foundation. The current implementation is a FastAPI modular monolith with PostgreSQL, SQLAlchemy 2, and Alembic. It is not ready for an enterprise pilot; see [implementation status](docs/implementation-status.md).

## Local setup with Docker

Requirements: Docker Desktop with Docker Compose.

1. Optionally copy `.env.example` to `.env` and change local ports or credentials.
2. Build and start PostgreSQL, the FastAPI API, and Next.js together:

   ```sh
   docker compose up --build -d
   docker compose ps
   ```

   The API container applies Alembic migrations before starting. PostgreSQL and private resume storage use named volumes. The development workspace is available at `http://localhost:3000`; API docs are at `http://localhost:8000/docs`.
3. On a fresh database, create the first organization administrator:

   ```sh
   docker compose exec api uv run python -m scripts.bootstrap_org --code ACME --name "Acme Industrial" --admin-name "Initial Administrator" --admin-email admin@example.com
   ```

   Enter and confirm a local password when prompted. Existing local database contents are preserved across container rebuilds. Avoid `docker compose down -v` unless you intend to delete the database and private resume volumes.

Useful commands:

```sh
docker compose logs -f api frontend
docker compose restart api frontend
docker compose down
```

The Compose configuration is for local development. Production deployments need production images, managed secrets, a random `JWT_SECRET`, and production-grade storage and operations configuration.

## API overview

- `POST /api/auth/login`, `POST /api/auth/refresh`, `POST /api/auth/logout`, `POST /api/auth/logout-all`, `GET /api/auth/me`
- `GET/POST /api/candidates`, `GET/PATCH /api/candidates/{id}`
- `GET/POST /api/candidates/{id}/resumes`, `GET /api/resumes/{id}/processing`, `POST /api/resumes/{id}/retry`, `GET /api/resumes/{id}/preview|download`
- `GET/POST /api/vacancies`, `PATCH /api/vacancies/{id}/status`
- `GET/POST /api/applications`, `PATCH /api/applications/{id}/status`
- `GET /api/departments`
- `GET /api/dashboard`, `GET /api/analytics/applications.csv`

The access token is returned for in-memory bearer use. The opaque refresh token is held in an HTTP-only cookie, rotated on refresh, and stored only as a hash. Refresh and logout require the double-submit CSRF header. All business queries include the authenticated organization context and composite tenant foreign keys remain in effect.

## Quality checks

```sh
cd backend
uv run pytest
uv run ruff check app/api app/schemas.py app/models/security.py app/models/__init__.py app/db/dependencies.py app/core/config.py app/main.py scripts tests migrations/versions/20261120_01_security_foundation.py
uv run alembic upgrade head --sql
```

Frontend checks from `frontend/`: `npm run lint`, `npm run typecheck`, `npm audit --audit-level=moderate`, and `npm run build`.

The final command generates SQL only; it does not connect to or modify a database.

## Documentation

- [Architecture](docs/architecture/overview.md)
- [Security](docs/security/session-design.md)
- [Deployment](docs/deployment/guide.md)
- [Operations](docs/operations/runbook.md)
- [Testing](docs/testing/strategy.md)
- [Implementation status and limitations](docs/implementation-status.md)
