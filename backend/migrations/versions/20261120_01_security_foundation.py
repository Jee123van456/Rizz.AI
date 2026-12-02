"""Add authentication, document processing, permissions, and indexes.

Revision ID: 20261120_01
Revises: efa340ece52d
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261120_01"
down_revision = "efa340ece52d"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_candidates_org_created_at", "candidates", ["organization_id", "created_at"])
    op.create_index("ix_resume_documents_org_candidate_checksum", "resume_documents", ["organization_id", "candidate_id", "checksum_sha256"])
    op.create_index("ix_resume_documents_org_candidate_version", "resume_documents", ["organization_id", "candidate_id", "version_number"])
    op.create_index("ix_vacancies_org_status_created", "vacancies", ["organization_id", "status", "created_at"])
    op.create_index("ix_applications_org_applied_at", "applications", ["organization_id", "applied_at"])
    op.create_index("ix_applications_org_vacancy_status", "applications", ["organization_id", "vacancy_id", "status"])
    op.create_index("ix_audit_logs_org_created_at", "audit_logs", ["organization_id", "created_at"])
    op.create_table(
        "login_attempts",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("identity_hash", sa.String(64), nullable=False),
        sa.Column("ip_hash", sa.String(64), nullable=False),
        sa.Column("succeeded", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("attempted_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_login_attempts_identity_time", "login_attempts", ["identity_hash", "attempted_at"])
    op.create_index("ix_login_attempts_ip_time", "login_attempts", ["ip_hash", "attempted_at"])
    op.create_table(
        "user_sessions",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("refresh_token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("family_id", sa.Uuid(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("replaced_by_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["organization_id", "user_id"], ["users.organization_id", "users.id"], name="fk_user_sessions_user"),
    )
    op.create_index("ix_user_sessions_family_id", "user_sessions", ["family_id"])
    op.create_table(
        "document_processing_jobs",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("resume_document_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="queued"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("extracted_data", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("error_code", sa.String(50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["organization_id", "resume_document_id"], ["resume_documents.organization_id", "resume_documents.id"], name="fk_document_processing_jobs_resume"),
    )
    op.create_index("ix_document_processing_jobs_status", "document_processing_jobs", ["organization_id", "status", "created_at"])
    op.create_table(
        "permissions",
        sa.Column("name", sa.String(100), primary_key=True),
        sa.Column("description", sa.String(255), nullable=False),
    )
    op.create_table(
        "role_permissions",
        sa.Column("organization_id", sa.Uuid(), primary_key=True),
        sa.Column("role_id", sa.Uuid(), primary_key=True),
        sa.Column("permission_name", sa.String(100), primary_key=True),
        sa.ForeignKeyConstraint(["organization_id", "role_id"], ["roles.organization_id", "roles.id"], name="fk_role_permissions_role"),
        sa.ForeignKeyConstraint(["permission_name"], ["permissions.name"], name="fk_role_permissions_permission"),
    )
    permissions = [
        ("candidates.read", "View candidate records"),
        ("candidates.create", "Create candidate records"),
        ("candidates.update", "Update candidate records"),
        ("resumes.upload", "Upload private resume documents"),
        ("resumes.preview", "Preview resume documents"),
        ("resumes.download", "Download resume documents"),
        ("vacancies.read", "View vacancies"),
        ("vacancies.manage", "Create and update vacancies"),
        ("vacancies.approve", "Approve vacancies for recruitment"),
        ("applications.manage", "Manage applications"),
        ("analytics.view", "View recruitment analytics"),
        ("users.manage", "Manage organization users and roles"),
    ]
    op.bulk_insert(
        sa.table(
            "permissions",
            sa.column("name", sa.String(100)),
            sa.column("description", sa.String(255)),
        ),
        [{"name": name, "description": description} for name, description in permissions],
    )
    op.execute("""
        INSERT INTO role_permissions (organization_id, role_id, permission_name)
        SELECT r.organization_id, r.id, p.name
        FROM roles r
        CROSS JOIN permissions p
        WHERE lower(r.name) IN ('super administrator', 'organization administrator', 'hr administrator')
           OR (lower(r.name) IN ('hr manager', 'recruiter') AND p.name IN
               ('candidates.read', 'candidates.create', 'candidates.update', 'resumes.upload', 'resumes.preview', 'resumes.download', 'vacancies.read', 'vacancies.manage', 'applications.manage', 'analytics.view'))
           OR (lower(r.name) = 'hiring manager' AND p.name IN ('candidates.read', 'vacancies.read', 'applications.manage'))
           OR (lower(r.name) IN ('read-only management user', 'department manager') AND p.name IN ('candidates.read', 'vacancies.read', 'analytics.view'))
        ON CONFLICT DO NOTHING
    """)


def downgrade() -> None:
    op.drop_table("role_permissions")
    op.drop_table("permissions")
    op.drop_index("ix_document_processing_jobs_status", table_name="document_processing_jobs")
    op.drop_table("document_processing_jobs")
    op.drop_index("ix_user_sessions_family_id", table_name="user_sessions")
    op.drop_table("user_sessions")
    op.drop_index("ix_login_attempts_ip_time", table_name="login_attempts")
    op.drop_index("ix_login_attempts_identity_time", table_name="login_attempts")
    op.drop_table("login_attempts")
    op.drop_index("ix_audit_logs_org_created_at", table_name="audit_logs")
    op.drop_index("ix_applications_org_vacancy_status", table_name="applications")
    op.drop_index("ix_applications_org_applied_at", table_name="applications")
    op.drop_index("ix_vacancies_org_status_created", table_name="vacancies")
    op.drop_index("ix_resume_documents_org_candidate_version", table_name="resume_documents")
    op.drop_index("ix_resume_documents_org_candidate_checksum", table_name="resume_documents")
    op.drop_index("ix_candidates_org_created_at", table_name="candidates")
