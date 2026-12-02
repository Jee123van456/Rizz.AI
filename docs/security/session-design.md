# Security and session design

## Authentication

- Passwords use Argon2id via `argon2-cffi`.
- Access tokens are short-lived HS256 JWTs carrying user, organization, and session IDs. Production requires a configured 32+ character signing secret.
- Refresh credentials are random opaque tokens. Only SHA-256 hashes are stored in `user_sessions`; refresh rotates credentials and detects reuse by revoking the token family.
- The browser receives refresh credentials in an HTTP-only, `SameSite=Strict` cookie. Refresh/logout also require a matching CSRF cookie and `X-CSRF-Token` header. The access token should remain in memory and be sent as a bearer token.
- Disabled users and organizations, revoked sessions, and expired sessions fail authentication.
- Users can revoke the current session or all their sessions; refresh rotation locks the session row to serialize concurrent refresh requests.
- Failed sign-ins are throttled at five per account fingerprint or thirty per network fingerprint within fifteen minutes. Fingerprints use HMAC with the server secret; attempt rows older than 30 days are pruned during login.

## Authorization and tenant isolation

Permission dependencies query the user's organization-scoped roles and permission grants. API handlers derive the tenant from the authenticated user. Candidate, vacancy, and application records remain protected by organization-aware foreign keys. Sensitive create/status/login/refresh/logout actions create audit records.

Resume upload accepts signature-checked PDF/DOCX only, enforces a size limit, stores under generated tenant/candidate/document keys with restrictive local permissions, and streams files only after tenant and permission checks. PDF previews and downloads are audited; DOCX files can be downloaded. Extracted values include confidence and source references and are never written into candidate facts until a recruiter confirms them. Scanned PDFs are marked `needs_ocr`.

## Current gaps

Invitation acceptance, email verification, password reset, MFA/recovery codes, session listing/revocation UI, complete role administration, CSRF origin validation, secure production host policy, malware scanning, encrypted private object storage, retention/deletion workflows, and RLS are not implemented. Resume parsing runs in in-process background tasks and is not durable across process restarts. OCR requires an approved provider. Production CORS origins must be explicitly configured. The initial organization account is created by the one-time bootstrap CLI and must be handled in a controlled environment. Do not expose the development JWT secret or use the development configuration in production.

No legal or DPDP compliance claim is made. A privacy/security review and threat model are required before processing real candidate data.
