# Implementation status — 20 November 2026

## Implemented in this working tree

- Added ATS operations: configurable pipelines, application recruiter assignments, stage history with reasons, candidate notes, recruiter tasks, screening questions/answers, interview scheduling and feedback.

- Preserved the existing 15-table initial PostgreSQL schema and migration.
- Added a follow-on migration for login attempts, refresh-token sessions, document-processing jobs, and database-backed permission grants (20 tables in the resulting schema).
- Added database-backed account/network login throttling with keyed fingerprints and a 30-day attempt retention window.
- Added Argon2id login, persistent login throttling, short-lived signed access tokens, hashed refresh tokens, refresh rotation/reuse detection, CSRF checks, and current/all-session logout.
- Added permission-checked, organization-scoped candidate list/create/read/update, vacancy list/create/approval, application list/create/status update, department list, dashboard counts, and CSV export APIs.
- Added private PDF/DOCX upload, versioning, signature and size checks, file preview/download auditing, background text parsing with evidence/confidence, retry handling, and manual profile review.
- Added audit events for authentication and principal talent/recruitment mutations.
- Added safe health/readiness endpoints, CORS configuration, security response headers, and a first-organization bootstrap CLI.
- Added Next.js sign-in, Overview, Talent, Recruitment, Applications, and Analytics screens connected to the backend APIs.
- Added eight automated API/security/input/parser tests and setup/security/operations documentation.

## Verified

- Python compilation: passed.
- Contract/security/parser tests: 8 passed.
- Targeted Ruff checks: passed.
- Alembic offline SQL generation: passed for both migration revisions.
- Frontend ESLint and TypeScript checks: passed.
- Frontend optimized production build: passed.
- `npm audit --audit-level=moderate`: zero vulnerabilities after updating Next.js/PostCSS.
- `pip-audit` against the exported Python dependency lock: no known vulnerabilities found.
- PostgreSQL connection: unavailable at `localhost:5433` (connection refused). Docker daemon is not running, so the database could not be started and no live migration was attempted.

## Not implemented / pilot blockers

- Invitation/MFA authentication screens, Copilot, Matching, Skills, Workforce, administration, system health, and audit log screens.
- User invitations, email verification, password reset, MFA, session listing/revocation UI, and complete user administration.
- Candidate archival/notes/history, OCR, malware scanning, production private object storage and retention controls, skills catalog APIs, semantic search, Copilot, AI provider integration, matching, and fuller evidence structures.
- Vacancy requirements, interview scheduling/feedback, offer/joining flow, richer analytics and plant filters.
- User/role administration UI, integration/security settings, system health UI, complete audit log query API, dark theme.
- PostgreSQL integration/tenant isolation tests, full workflow tests, CI, production Docker image, backups/restore drill, deployment/rollback automation, monitoring, and continuous vulnerability scanning.

Resume processing currently uses in-process FastAPI background tasks; it is not durable across process restarts. The product is not production-ready and should not receive real candidate or employee data. External mail, AI, private object storage, OCR, malware scanning, and observability integrations require configuration and security review.
