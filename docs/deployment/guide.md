# Deployment guide

This repository is suitable for local development only. Production-shaped environment templates are in `backend/.env.production.example` and `frontend/.env.production.example`; they contain placeholders, not deployable credentials. No production deployment is configured.

## Local database and migration

Start the PostgreSQL service with `docker compose up -d db`, verify with `docker compose ps`, then from `backend/` run `uv sync` and `uv run alembic upgrade head`. Alembic upgrades are additive. Review generated migrations and database backup state before applying to any shared environment. The current migration chain is `efa340ece52d` → `20261120_01`.

## Production prerequisites

Before deploying, provide managed PostgreSQL with encrypted backups, a secret manager, TLS termination, a production `DATABASE_URL`, a random `JWT_SECRET`, explicit allowed browser origins, private file storage, email delivery, malware scanning, error monitoring, and a reviewed migration/rollback process. Configure `APP_ENV=production`. Do not use local Compose credentials or the development JWT key.

Build and deploy procedures, CI, container production image, staging, automated rollback, and a verified backup restore are outstanding. Never run schema downgrade as a production rollback strategy; use a reviewed forward repair migration.
