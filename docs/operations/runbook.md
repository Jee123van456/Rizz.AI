# Operations runbook

## Health

- `/health`: process liveness.
- `/health/database`: database dependency status; response avoids exposing internal connection details.
- `/ready`: returns 503 if PostgreSQL cannot be queried.

## Local troubleshooting

1. Run `docker compose ps` and verify the `db` health status.
2. Check that `backend/.env` points to `localhost:5433` and its local password matches Compose configuration. Never paste `.env` contents into logs or tickets.
3. Run `cd backend && uv run alembic current` to inspect the database revision. This requires a running database.
4. Use `uv run alembic upgrade head` only after confirming the target database and reviewing backups.

## Recovery and incident notes

Automated backup, restore, retention, alerting, and incident-response procedures have not been configured or validated. Do not claim recoverability until restore drills are completed. Revoke user sessions by updating the matching organization/user session rows in a reviewed incident procedure; a supported administrative UI is not yet available.
