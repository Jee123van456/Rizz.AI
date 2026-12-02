# Testing

The current automated suite covers API liveness, unauthenticated access denial, access-token tenant/session claims, Argon2 password hashing, persistent login-throttle thresholds, candidate input validation, DOCX extraction, and scanned-PDF OCR fallback. Run it with `cd backend && uv run pytest` (8 tests).

The Alembic chain is also rendered to SQL with `uv run alembic upgrade head --sql`; this validates offline migration generation only. It does not validate the live PostgreSQL schema or execute a migration.

Frontend dependency audit (`npm audit --audit-level=moderate`) and Python dependency audit (`pip-audit` against the exported lock) reported no known vulnerabilities during this implementation pass. These are point-in-time checks, not continuous monitoring.

Database integration tests, tenant cross-access tests against PostgreSQL, refresh rotation/reuse tests, upload endpoint/storage integration tests, analytics calculations, frontend tests, end-to-end hiring flow, security scanning, and restore drills remain outstanding. Add these when the relevant modules and test database are available.
