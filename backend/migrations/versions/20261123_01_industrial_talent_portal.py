"""Industrial talent discovery and department shortlisting portal.

Revision ID: 20261123_01
Revises: 20261122_01
"""
import sqlalchemy as sa
import uuid
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261123_01"
down_revision = "20261122_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "department_recruitment_requirements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("department_id", sa.Uuid(), nullable=False),
        sa.Column("plant_id", sa.Uuid(), nullable=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("job_role", sa.String(200), nullable=True),
        sa.Column("number_of_positions", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("experience_min_months", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("experience_max_months", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(30), server_default=sa.text("'draft'"), nullable=False),
        sa.Column("definition", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_requirements_organization"),
        sa.ForeignKeyConstraint(["organization_id", "department_id"], ["departments.organization_id", "departments.id"], name="fk_requirements_department"),
        sa.ForeignKeyConstraint(["organization_id", "plant_id"], ["plants.organization_id", "plants.id"], name="fk_requirements_plant"),
        sa.ForeignKeyConstraint(["organization_id", "created_by"], ["users.organization_id", "users.id"], name="fk_requirements_created_by"),
        sa.PrimaryKeyConstraint("id", name="pk_department_recruitment_requirements"),
        sa.UniqueConstraint("organization_id", "id", name="uq_requirements_organization_id"),
    )
    op.create_index("ix_requirements_org_department_status", "department_recruitment_requirements", ["organization_id", "department_id", "status"])

    op.create_table(
        "requirement_versions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("requirement_id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("definition", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_requirement_versions_organization"),
        sa.ForeignKeyConstraint(["organization_id", "requirement_id"], ["department_recruitment_requirements.organization_id", "department_recruitment_requirements.id"], name="fk_requirement_versions_requirement"),
        sa.ForeignKeyConstraint(["organization_id", "created_by"], ["users.organization_id", "users.id"], name="fk_requirement_versions_created_by"),
        sa.PrimaryKeyConstraint("id", name="pk_requirement_versions"),
        sa.UniqueConstraint("organization_id", "requirement_id", "version", name="uq_requirement_version"),
    )

    op.create_table(
        "candidate_requirement_evaluations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("requirement_id", sa.Uuid(), nullable=False),
        sa.Column("candidate_id", sa.Uuid(), nullable=False),
        sa.Column("resume_document_id", sa.Uuid(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("match_score", sa.Numeric(5, 2), nullable=False),
        sa.Column("match_category", sa.String(40), nullable=False),
        sa.Column("mandatory_results", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("preferred_results", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("explanation", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("evidence", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("verified", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_evaluations_organization"),
        sa.ForeignKeyConstraint(["organization_id", "requirement_id"], ["department_recruitment_requirements.organization_id", "department_recruitment_requirements.id"], name="fk_evaluations_requirement"),
        sa.ForeignKeyConstraint(["organization_id", "candidate_id"], ["candidates.organization_id", "candidates.id"], name="fk_evaluations_candidate"),
        sa.PrimaryKeyConstraint("id", name="pk_candidate_requirement_evaluations"),
        sa.UniqueConstraint("organization_id", "requirement_id", "candidate_id", "version", name="uq_candidate_requirement_evaluation"),
    )
    op.create_index("ix_evaluations_org_category_score", "candidate_requirement_evaluations", ["organization_id", "match_category", "match_score"])

    op.create_table(
        "department_candidate_shortlists",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("requirement_id", sa.Uuid(), nullable=False),
        sa.Column("candidate_id", sa.Uuid(), nullable=False),
        sa.Column("stage", sa.String(40), server_default=sa.text("'Discovered'"), nullable=False),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("assigned_to", sa.Uuid(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_shortlists_organization"),
        sa.ForeignKeyConstraint(["organization_id", "requirement_id"], ["department_recruitment_requirements.organization_id", "department_recruitment_requirements.id"], name="fk_shortlists_requirement"),
        sa.ForeignKeyConstraint(["organization_id", "candidate_id"], ["candidates.organization_id", "candidates.id"], name="fk_shortlists_candidate"),
        sa.ForeignKeyConstraint(["organization_id", "assigned_to"], ["users.organization_id", "users.id"], name="fk_shortlists_assigned_to"),
        sa.PrimaryKeyConstraint("id", name="pk_department_candidate_shortlists"),
        sa.UniqueConstraint("organization_id", "id", name="uq_shortlists_organization_id"),
        sa.UniqueConstraint("organization_id", "requirement_id", "candidate_id", "active", name="uq_active_shortlist_candidate_requirement"),
    )
    op.create_index("ix_shortlists_org_requirement_stage", "department_candidate_shortlists", ["organization_id", "requirement_id", "stage"])

    op.create_table(
        "shortlist_stage_history",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("shortlist_id", sa.Uuid(), nullable=False),
        sa.Column("from_stage", sa.String(40), nullable=True),
        sa.Column("to_stage", sa.String(40), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("changed_by", sa.Uuid(), nullable=False),
        sa.Column("changed_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_shortlist_history_organization"),
        sa.ForeignKeyConstraint(["organization_id", "shortlist_id"], ["department_candidate_shortlists.organization_id", "department_candidate_shortlists.id"], name="fk_shortlist_history_shortlist"),
        sa.ForeignKeyConstraint(["organization_id", "changed_by"], ["users.organization_id", "users.id"], name="fk_shortlist_history_user"),
        sa.PrimaryKeyConstraint("id", name="pk_shortlist_stage_history"),
    )

    op.create_table(
        "department_manager_reviews",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("requirement_id", sa.Uuid(), nullable=False),
        sa.Column("candidate_id", sa.Uuid(), nullable=False),
        sa.Column("reviewer_id", sa.Uuid(), nullable=False),
        sa.Column("decision", sa.String(40), nullable=False),
        sa.Column("feedback", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_manager_reviews_organization"),
        sa.ForeignKeyConstraint(["organization_id", "requirement_id"], ["department_recruitment_requirements.organization_id", "department_recruitment_requirements.id"], name="fk_manager_reviews_requirement"),
        sa.ForeignKeyConstraint(["organization_id", "candidate_id"], ["candidates.organization_id", "candidates.id"], name="fk_manager_reviews_candidate"),
        sa.ForeignKeyConstraint(["organization_id", "reviewer_id"], ["users.organization_id", "users.id"], name="fk_manager_reviews_reviewer"),
        sa.PrimaryKeyConstraint("id", name="pk_department_manager_reviews"),
    )

    departments = [
        ("ROLLING_MILL", "Rolling Mill Division"),
        ("ANNEALING", "Annealing"),
        ("PICKLING", "Pickling Plant"),
        ("BRIGHT_BAR", "Bright Bar Division"),
        ("HEAT_TREATMENT", "Heat Treatment"),
        ("COIL_YARD", "Coil Yard Division"),
        ("BLOOMING_MILL", "Blooming Mill"),
        ("MECHANICAL_MAINT", "Mechanical Maintenance Department"),
    ]
    bind = op.get_bind()
    department_table = sa.table("departments", sa.column("id", sa.Uuid()), sa.column("organization_id", sa.Uuid()), sa.column("name", sa.String()), sa.column("code", sa.String()), sa.column("description", sa.Text()), sa.column("is_active", sa.Boolean()))
    organizations = bind.execute(sa.text("SELECT id FROM organizations")).scalars()
    for organization_id in organizations:
        for code, name in departments:
            existing = bind.execute(sa.text("SELECT 1 FROM departments WHERE organization_id=:org AND code=:code"), {"org": organization_id, "code": code}).first()
            if not existing:
                bind.execute(
                    sa.text("""
                        INSERT INTO departments (id, organization_id, name, code, description, is_active)
                        VALUES (:id, :organization_id, :name, :code, :description, true)
                    """),
                    {"id": uuid.uuid4(), "organization_id": organization_id, "name": name, "code": code, "description": f"Industrial talent workspace for {name}"},
                )

    permissions = [
        ("industrial_requirements.manage", "Create and manage industrial recruitment requirements"),
        ("industrial_shortlists.manage", "Manage department candidate shortlists"),
        ("industrial_manager.review", "Review candidates for assigned departments"),
        ("industrial_exports.create", "Export authorized industrial talent results"),
    ]
    op.bulk_insert(sa.table("permissions", sa.column("name", sa.String()), sa.column("description", sa.String())),
                   [{"name": name, "description": description} for name, description in permissions])
    op.execute("""
        INSERT INTO role_permissions (organization_id, role_id, permission_name)
        SELECT r.organization_id, r.id, p.name
        FROM roles r
        CROSS JOIN permissions p
        WHERE p.name IN ('industrial_requirements.manage','industrial_shortlists.manage','industrial_exports.create')
          AND lower(r.name) IN ('super administrator','organization administrator','hr administrator','hr manager','recruiter')
        ON CONFLICT DO NOTHING
    """)
    op.execute("""
        INSERT INTO role_permissions (organization_id, role_id, permission_name)
        SELECT r.organization_id, r.id, p.name
        FROM roles r
        CROSS JOIN permissions p
        WHERE p.name='industrial_manager.review'
          AND lower(r.name) IN ('super administrator','organization administrator','hiring manager','department manager')
        ON CONFLICT DO NOTHING
    """)


def downgrade() -> None:
    op.drop_table("department_manager_reviews")
    op.drop_table("shortlist_stage_history")
    op.drop_index("ix_shortlists_org_requirement_stage", table_name="department_candidate_shortlists")
    op.drop_table("department_candidate_shortlists")
    op.drop_index("ix_evaluations_org_category_score", table_name="candidate_requirement_evaluations")
    op.drop_table("candidate_requirement_evaluations")
    op.drop_table("requirement_versions")
    op.drop_index("ix_requirements_org_department_status", table_name="department_recruitment_requirements")
    op.drop_table("department_recruitment_requirements")
