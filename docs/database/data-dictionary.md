# Rizz.ai — Database Data Dictionary

**Database:** PostgreSQL 16  
**ORM:** SQLAlchemy 2  
**Migration Tool:** Alembic  
**Primary Key Strategy:** UUID  
**Timestamp Strategy:** TIMESTAMPTZ  

---

## 1. Organizations

Purpose: Stores organization or tenant information.

| Column | PostgreSQL Type | Constraints |
|---|---|---|
| id | UUID | Primary Key |
| name | VARCHAR(200) | NOT NULL |
| code | VARCHAR(50) | NOT NULL |
| is_active | BOOLEAN | NOT NULL, DEFAULT TRUE |
| created_at | TIMESTAMPTZ | NOT NULL |
| updated_at | TIMESTAMPTZ | NOT NULL |

Unique constraint: (code)

## 2. Users

Purpose: Stores authorized Rizz.ai user accounts.

| Column | PostgreSQL Type | Constraints |
|---|---|---|
| id | UUID | Primary Key |
| organization_id | UUID | Foreign Key, NOT NULL |
| full_name | VARCHAR(150) | NOT NULL |
| email | VARCHAR(255) | NOT NULL |
| password_hash | VARCHAR(255) | NOT NULL |
| is_active | BOOLEAN | NOT NULL, DEFAULT TRUE |
| created_at | TIMESTAMPTZ | NOT NULL |
| updated_at | TIMESTAMPTZ | NOT NULL |

Unique constraint: (organization_id, email)

## 3. Roles

Purpose: Defines organization-specific access roles.

| Column | PostgreSQL Type | Constraints |
|---|---|---|
| id | UUID | Primary Key |
| organization_id | UUID | Foreign Key, NOT NULL |
| name | VARCHAR(80) | NOT NULL |
| description | TEXT | NULL |

Unique constraint: (organization_id, name)

## 4. User Roles

Purpose: Connects users with their assigned roles.

| Column | PostgreSQL Type | Constraints |
|---|---|---|
| organization_id | UUID | Foreign Key, NOT NULL |
| user_id | UUID | Foreign Key, NOT NULL |
| role_id | UUID | Foreign Key, NOT NULL |

Primary Key: (organization_id, user_id, role_id)

The user and role must belong to the same organization.

## 5. Plants

Purpose: Stores industrial plant or facility information.

| Column | PostgreSQL Type | Constraints |
|---|---|---|
| id | UUID | Primary Key |
| organization_id | UUID | Foreign Key, NOT NULL |
| name | VARCHAR(150) | NOT NULL |
| location | VARCHAR(255) | NULL |
| is_active | BOOLEAN | NOT NULL, DEFAULT TRUE |

Unique constraint: (organization_id, name)

## 6. Departments

Purpose: Stores company department information.

| Column | PostgreSQL Type | Constraints |
|---|---|---|
| id | UUID | Primary Key |
| organization_id | UUID | Foreign Key, NOT NULL |
| name | VARCHAR(150) | NOT NULL |
| code | VARCHAR(50) | NOT NULL |
| description | TEXT | NULL |
| is_active | BOOLEAN | NOT NULL, DEFAULT TRUE |

Unique constraint: (organization_id, code)

## 7. Department Plants

Purpose: Maps departments to plants.

| Column | PostgreSQL Type | Constraints |
|---|---|---|
| organization_id | UUID | Foreign Key, NOT NULL |
| department_id | UUID | Foreign Key, NOT NULL |
| plant_id | UUID | Foreign Key, NOT NULL |

Primary Key: (organization_id, department_id, plant_id)

Both linked records must belong to the same organization.

## 8. Candidates

Purpose: Stores candidate profile information.

| Column | PostgreSQL Type | Constraints |
|---|---|---|
| id | UUID | Primary Key |
| organization_id | UUID | Foreign Key, NOT NULL |
| full_name | VARCHAR(200) | NOT NULL |
| email | VARCHAR(255) | NULL |
| phone | VARCHAR(30) | NULL |
| total_experience_months | INTEGER | NULL |
| highest_qualification | VARCHAR(150) | NULL |
| current_company | VARCHAR(200) | NULL |
| source | VARCHAR(100) | NULL |
| created_at | TIMESTAMPTZ | NOT NULL |
| updated_at | TIMESTAMPTZ | NOT NULL |

Email and phone are not globally unique. Duplicate detection will use a separate matching process.

## 9. Resume Documents

Purpose: Stores metadata for privately stored resume files.

| Column | PostgreSQL Type | Constraints |
|---|---|---|
| id | UUID | Primary Key |
| organization_id | UUID | Foreign Key, NOT NULL |
| candidate_id | UUID | Foreign Key, NOT NULL |
| original_filename | VARCHAR(255) | NOT NULL |
| storage_key | VARCHAR(500) | NOT NULL |
| mime_type | VARCHAR(100) | NOT NULL |
| file_size_bytes | BIGINT | NOT NULL |
| checksum_sha256 | VARCHAR(64) | NULL |
| version_number | INTEGER | NOT NULL |
| processing_status | VARCHAR(30) | NOT NULL |
| uploaded_by | UUID | Foreign Key to users, NOT NULL |
| uploaded_at | TIMESTAMPTZ | NOT NULL |

Resume file contents are stored outside PostgreSQL in private object storage.

## 10. Skills

Purpose: Stores the organization's technical and professional skill catalog.

| Column | PostgreSQL Type | Constraints |
|---|---|---|
| id | UUID | Primary Key |
| organization_id | UUID | Foreign Key, NOT NULL |
| name | VARCHAR(150) | NOT NULL |
| category | VARCHAR(100) | NULL |
| created_at | TIMESTAMPTZ | NOT NULL |

Unique constraint: (organization_id, name)

## 11. Candidate Skills

Purpose: Connects candidates to skills and records verification details.

| Column | PostgreSQL Type | Constraints |
|---|---|---|
| organization_id | UUID | Foreign Key, NOT NULL |
| candidate_id | UUID | Foreign Key, NOT NULL |
| skill_id | UUID | Foreign Key, NOT NULL |
| proficiency | VARCHAR(50) | NULL |
| years_experience | NUMERIC(4,1) | NULL |
| extraction_source | VARCHAR(50) | NULL |
| source_document_id | UUID | Nullable Foreign Key to resume_documents |
| confidence_score | NUMERIC(4,3) | NULL |
| is_verified | BOOLEAN | NOT NULL, DEFAULT FALSE |
| verified_by | UUID | Nullable Foreign Key to users |
| verified_at | TIMESTAMPTZ | NULL |

Primary Key: (organization_id, candidate_id, skill_id)

Confidence score must be between 0 and 1 when provided.

## 12. Vacancies

Purpose: Stores approved recruitment openings.

| Column | PostgreSQL Type | Constraints |
|---|---|---|
| id | UUID | Primary Key |
| organization_id | UUID | Foreign Key, NOT NULL |
| department_id | UUID | Foreign Key, NOT NULL |
| title | VARCHAR(200) | NOT NULL |
| description | TEXT | NULL |
| experience_min_months | INTEGER | NOT NULL |
| experience_max_months | INTEGER | NULL |
| status | VARCHAR(30) | NOT NULL |
| created_at | TIMESTAMPTZ | NOT NULL |

## 13. Applications

Purpose: Connects candidates to vacancies.

| Column | PostgreSQL Type | Constraints |
|---|---|---|
| id | UUID | Primary Key |
| organization_id | UUID | Foreign Key, NOT NULL |
| candidate_id | UUID | Foreign Key, NOT NULL |
| vacancy_id | UUID | Foreign Key, NOT NULL |
| status | VARCHAR(40) | NOT NULL |
| applied_at | TIMESTAMPTZ | NOT NULL |

Unique constraint: (organization_id, candidate_id, vacancy_id)

## 14. Candidate Notes

Purpose: Stores recruiter notes about candidates.

| Column | PostgreSQL Type | Constraints |
|---|---|---|
| id | UUID | Primary Key |
| organization_id | UUID | Foreign Key, NOT NULL |
| candidate_id | UUID | Foreign Key, NOT NULL |
| created_by | UUID | Foreign Key to users, NOT NULL |
| note | TEXT | NOT NULL |
| created_at | TIMESTAMPTZ | NOT NULL |

## 15. Audit Logs

Purpose: Records important system and user activities.

| Column | PostgreSQL Type | Constraints |
|---|---|---|
| id | UUID | Primary Key |
| organization_id | UUID | Foreign Key, NOT NULL |
| user_id | UUID | Nullable Foreign Key to users |
| action | VARCHAR(100) | NOT NULL |
| entity_type | VARCHAR(100) | NOT NULL |
| entity_id | UUID | NULL |
| before_data | JSONB | NULL |
| after_data | JSONB | NULL |
| request_id | VARCHAR(100) | NULL |
| created_at | TIMESTAMPTZ | NOT NULL |

Audit records should be append-only and access-controlled.

---

## 16. Database Integrity and Security Rules

1. Tenant-owned records must include organization_id.
2. Foreign keys must prevent invalid relationships.
3. Composite foreign keys should enforce organization consistency between linked records.
4. User emails should be unique within an organization.
5. Candidate duplicate detection must not automatically merge records.
6. Resume file contents must remain outside PostgreSQL.
7. Resume downloads must require backend authorization.
8. Passwords must be stored using secure password hashing.
9. Skill extraction must preserve provenance and confidence.
10. Only authorized recruiters can verify extracted skills.
11. Audit logs must not expose passwords, tokens or unnecessary sensitive information.
12. AI-generated recommendations must not automatically reject candidates.

## 17. Indexing Strategy

Initial indexes should cover:

- users (organization_id, email)
- candidates (organization_id, full_name)
- candidates (organization_id, email)
- candidates (organization_id, phone)
- resume_documents (organization_id, candidate_id)
- resume_documents (organization_id, checksum_sha256)
- skills (organization_id, name)
- vacancies (organization_id, department_id, status)
- applications (organization_id, candidate_id)
- applications (organization_id, vacancy_id)
- audit_logs (organization_id, created_at)

Indexes will be created through Alembic migrations.

## 18. Implementation Notes

- Use UUID primary keys.
- Use timezone-aware timestamps.
- Use SQLAlchemy 2 declarative models.
- Use Alembic for schema migrations.
- Use PostgreSQL constraints for data integrity.
- Use private object storage for resumes.
- Enforce authorization and tenant filtering in backend services.
- Review indexes against actual query patterns before production.

## 19. Composite Foreign-Key Requirements

To enforce tenant isolation at the database level, tenant-owned parent tables must expose a unique constraint on (organization_id, id).

Required unique constraints:

- users: UNIQUE (organization_id, id)
- roles: UNIQUE (organization_id, id)
- plants: UNIQUE (organization_id, id)
- departments: UNIQUE (organization_id, id)
- candidates: UNIQUE (organization_id, id)
- resume_documents: UNIQUE (organization_id, id)
- skills: UNIQUE (organization_id, id)
- vacancies: UNIQUE (organization_id, id)

Required composite foreign keys:

| Child Table | Columns | Referenced Table |
|---|---|---|
| user_roles | (organization_id, user_id) | users |
| user_roles | (organization_id, role_id) | roles |
| department_plants | (organization_id, department_id) | departments |
| department_plants | (organization_id, plant_id) | plants |
| resume_documents | (organization_id, candidate_id) | candidates |
| resume_documents | (organization_id, uploaded_by) | users |
| candidate_skills | (organization_id, candidate_id) | candidates |
| candidate_skills | (organization_id, skill_id) | skills |
| candidate_skills | (organization_id, source_document_id) | resume_documents |
| candidate_skills | (organization_id, verified_by) | users |
| vacancies | (organization_id, department_id) | departments |
| applications | (organization_id, candidate_id) | candidates |
| applications | (organization_id, vacancy_id) | vacancies |
| candidate_notes | (organization_id, candidate_id) | candidates |
| candidate_notes | (organization_id, created_by) | users |
| audit_logs | (organization_id, user_id) | users |

Nullable foreign-key columns must retain their nullable behavior.

These constraints must be implemented using SQLAlchemy ForeignKeyConstraint definitions and corresponding PostgreSQL constraints through Alembic migrations.

The application must still enforce authorization and tenant filtering. Database constraints are an additional protection, not a replacement.

## 20. Security Foundation Extension (migration `20261120_01`)

| Table | Purpose | Tenant constraints |
|---|---|---|
| user_sessions | Hashed refresh token, session family, expiry, revocation, and rotation link | Composite FK `(organization_id, user_id)` → users |
| login_attempts | HMAC fingerprints of failed account/network sign-ins and attempt timestamps | Fingerprints only; expired rows pruned after 30 days |
| document_processing_jobs | Parsing state, retry count, structured extraction, and safe error code | Composite FK `(organization_id, resume_document_id)` → resume_documents |
| permissions | Global permission catalog | Permission name primary key |
| role_permissions | Role-to-permission grants | Composite FK to tenant role; FK to global permission |

Refresh tokens are never stored in plaintext. The permission catalog is global, while role grants remain organization-scoped. The migration seeds grants for pre-existing role names; the first-organization bootstrap CLI assigns all current permissions to its organization administrator.
