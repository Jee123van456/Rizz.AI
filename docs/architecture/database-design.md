
# Rizz.ai Database Design

## 1. Database Strategy

- Database: PostgreSQL 16
- ORM: SQLAlchemy 2
- Migrations: Alembic
- Primary keys: UUID
- Architecture: Modular monolith
- Initial organization: Single organization
- Future capability: Multi-organization

## 2. Organization Management

### organizations
- id: UUID, primary key
- name: VARCHAR(200)
- code: VARCHAR(50), unique
- is_active: BOOLEAN
- created_at: TIMESTAMPTZ
- updated_at: TIMESTAMPTZ

### users
- id: UUID, primary key
- organization_id: UUID, foreign key
- full_name: VARCHAR(150)
- email: VARCHAR(255)
- password_hash: VARCHAR(255)
- is_active: BOOLEAN
- created_at: TIMESTAMPTZ
- updated_at: TIMESTAMPTZ

### roles
- id: UUID, primary key
- organization_id: UUID, foreign key
- name: VARCHAR(50)
- description: TEXT

### user_roles
- user_id: UUID, foreign key
- role_id: UUID, foreign key
- Primary key: user_id + role_id

## 3. Plant and Department Management

### plants
- id: UUID, primary key
- organization_id: UUID, foreign key
- name: VARCHAR(150)
- location: VARCHAR(255)
- is_active: BOOLEAN

### departments
- id: UUID, primary key
- organization_id: UUID, foreign key
- name: VARCHAR(150)
- code: VARCHAR(50)
- description: TEXT
- is_active: BOOLEAN

### department_plants
- department_id: UUID, foreign key
- plant_id: UUID, foreign key
- Primary key: department_id + plant_id

## 4. Candidate Management

### candidates
- id: UUID, primary key
- organization_id: UUID, foreign key
- full_name: VARCHAR(200)
- email: VARCHAR(255), nullable
- phone: VARCHAR(30), nullable
- total_experience_months: INTEGER, nullable
- highest_qualification: VARCHAR(150), nullable
- current_company: VARCHAR(200), nullable
- source: VARCHAR(100), nullable
- created_at: TIMESTAMPTZ
- updated_at: TIMESTAMPTZ

### resume_documents
- id: UUID, primary key
- organization_id: UUID, foreign key
- candidate_id: UUID, foreign key
- original_filename: VARCHAR(255)
- storage_key: VARCHAR(500)
- mime_type: VARCHAR(100)
- file_size_bytes: BIGINT
- uploaded_by: UUID, foreign key to users
- uploaded_at: TIMESTAMPTZ

## 5. Skills Management

### skills
- id: UUID, primary key
- organization_id: UUID, foreign key
- name: VARCHAR(150)
- category: VARCHAR(100)
- created_at: TIMESTAMPTZ

### candidate_skills
- candidate_id: UUID, foreign key
- skill_id: UUID, foreign key
- proficiency: VARCHAR(50), nullable
- years_experience: NUMERIC(4,1), nullable
- extraction_source: VARCHAR(50)
- confidence_score: NUMERIC(4,3), nullable
- is_verified: BOOLEAN
- verified_by: UUID, nullable, foreign key to users
- Primary key: candidate_id + skill_id

## 6. Recruitment Management

### vacancies
- id: UUID, primary key
- organization_id: UUID, foreign key
- department_id: UUID, foreign key
- title: VARCHAR(200)
- description: TEXT
- experience_min_months: INTEGER
- experience_max_months: INTEGER, nullable
- status: VARCHAR(30)
- created_at: TIMESTAMPTZ

### applications
- id: UUID, primary key
- organization_id: UUID, foreign key
- candidate_id: UUID, foreign key
- vacancy_id: UUID, foreign key
- status: VARCHAR(50)
- applied_at: TIMESTAMPTZ

## 7. Recruiter Activity

### candidate_notes
- id: UUID, primary key
- organization_id: UUID, foreign key
- candidate_id: UUID, foreign key
- created_by: UUID, foreign key to users
- note: TEXT
- created_at: TIMESTAMPTZ

### audit_logs
- id: UUID, primary key
- organization_id: UUID, foreign key
- user_id: UUID, nullable, foreign key
- action: VARCHAR(100)
- entity_type: VARCHAR(100)
- entity_id: UUID, nullable
- created_at: TIMESTAMPTZ

## 8. Data Integrity

- Every tenant-owned record must belong to an organization.
- Candidate email and phone are nullable.
- Duplicate candidates must be detected, not automatically merged.
- A candidate can have multiple resume documents.
- A candidate can have multiple skills.
- Candidate and vacancy relationships are managed through applications.
- Candidate skill extraction must preserve provenance.
- Recruiters must verify extracted skills when necessary.

## 9. Security

- Passwords are stored as secure password hashes, never plaintext.
- Authorization is enforced by the backend.
- Tenant boundaries must be enforced on every query.
- Resume files are stored outside PostgreSQL.
- Resume access must be authorized.
- Sensitive operations must be audited.
