# Architecture

Rizz.ai is a modular monolith. FastAPI serves the API, SQLAlchemy 2 models the PostgreSQL data, and Alembic versions schema changes. The initial migration creates the existing 15 organization-aware business tables. The next migration adds login attempt throttles, refresh sessions, document-processing jobs, and a permission catalog without editing the initial migration.

```text
Browser / API client
        │ HTTPS, bearer access token, CSRF-protected refresh cookie
        ▼
FastAPI routes ── authentication and permission dependencies
        │ organization-scoped SQLAlchemy session
        ├── talent and recruitment services
        └── PostgreSQL (tenant composite keys, audit events)
```

Current API modules: `app/api/auth.py` and `app/api/talent.py`. The Next.js frontend currently provides Overview, Talent (including resume upload and review), Recruitment, Applications, and Analytics screens. Resume files use private local filesystem storage for development; a private object-storage adapter is not configured. PDF/DOCX parsing is deterministic, evidence-referenced, and remains human-reviewed. OCR and AI provider integration are not available.

Tenant identity comes from a signed access token, never from a client-supplied organization ID. Every current candidate, vacancy, application, and analytics query scopes by the authenticated user's `organization_id`; linked records are additionally guarded by organization-aware composite foreign keys.

The migration `20261120_01` adds `login_attempts`, `user_sessions`, `document_processing_jobs`, `permissions`, and `role_permissions`, plus indexes for the implemented query paths. PostgreSQL RLS is not enabled; SQL authorization plus composite constraints are the current defense layers.
