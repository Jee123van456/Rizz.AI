"""Add ATS pipelines, history, screening, tasks and interviews.

Revision ID: 20261123_04
Revises: 20261123_03
"""
import sqlalchemy as sa
import uuid
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261123_04"
down_revision = "20261123_03"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_applications_organization_id",
        "applications",
        ["organization_id", "id"],
    )
    op.create_table(
        "recruitment_pipelines",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("vacancy_id", sa.Uuid(), nullable=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_recruitment_pipelines_org"),
        sa.ForeignKeyConstraint(["organization_id", "vacancy_id"], ["vacancies.organization_id", "vacancies.id"], name="fk_recruitment_pipelines_vacancy"),
        sa.PrimaryKeyConstraint("id", name="pk_recruitment_pipelines"),
        sa.UniqueConstraint("organization_id", "id", name="uq_recruitment_pipelines_org_id"),
    )
    op.create_index("ix_recruitment_pipelines_org_vacancy", "recruitment_pipelines", ["organization_id", "vacancy_id"])

    op.create_table(
        "recruitment_pipeline_stages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("pipeline_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("slug", sa.String(100), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("is_terminal", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_pipeline_stages_org"),
        sa.ForeignKeyConstraint(["organization_id", "pipeline_id"], ["recruitment_pipelines.organization_id", "recruitment_pipelines.id"], name="fk_pipeline_stages_pipeline"),
        sa.PrimaryKeyConstraint("id", name="pk_recruitment_pipeline_stages"),
        sa.UniqueConstraint("organization_id", "pipeline_id", "slug", name="uq_pipeline_stage_slug"),
        sa.UniqueConstraint("organization_id", "pipeline_id", "position", name="uq_pipeline_stage_position"),
    )

    op.create_table(
        "application_stage_history",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("application_id", sa.Uuid(), nullable=False),
        sa.Column("from_status", sa.String(40), nullable=True),
        sa.Column("to_status", sa.String(40), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("changed_by", sa.Uuid(), nullable=False),
        sa.Column("changed_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_application_stage_history_org"),
        sa.ForeignKeyConstraint(["organization_id", "application_id"], ["applications.organization_id", "applications.id"], name="fk_application_stage_history_application"),
        sa.ForeignKeyConstraint(["organization_id", "changed_by"], ["users.organization_id", "users.id"], name="fk_application_stage_history_user"),
        sa.PrimaryKeyConstraint("id", name="pk_application_stage_history"),
    )
    op.create_index("ix_application_stage_history_org_application", "application_stage_history", ["organization_id", "application_id"])

    op.create_table(
        "application_assignments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("application_id", sa.Uuid(), nullable=False),
        sa.Column("recruiter_id", sa.Uuid(), nullable=False),
        sa.Column("assigned_by", sa.Uuid(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_application_assignments_org"),
        sa.ForeignKeyConstraint(["organization_id", "application_id"], ["applications.organization_id", "applications.id"], name="fk_application_assignments_application"),
        sa.ForeignKeyConstraint(["organization_id", "recruiter_id"], ["users.organization_id", "users.id"], name="fk_application_assignments_recruiter"),
        sa.ForeignKeyConstraint(["organization_id", "assigned_by"], ["users.organization_id", "users.id"], name="fk_application_assignments_assigned_by"),
        sa.PrimaryKeyConstraint("id", name="pk_application_assignments"),
        sa.UniqueConstraint("organization_id", "application_id", "recruiter_id", name="uq_application_recruiter_assignment"),
    )

    op.create_table(
        "screening_questions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("vacancy_id", sa.Uuid(), nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("required", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_screening_questions_org"),
        sa.ForeignKeyConstraint(["organization_id", "vacancy_id"], ["vacancies.organization_id", "vacancies.id"], name="fk_screening_questions_vacancy"),
        sa.ForeignKeyConstraint(["organization_id", "created_by"], ["users.organization_id", "users.id"], name="fk_screening_questions_creator"),
        sa.PrimaryKeyConstraint("id", name="pk_screening_questions"),
        sa.UniqueConstraint("organization_id", "id", name="uq_screening_questions_org_id"),
        sa.UniqueConstraint("organization_id", "vacancy_id", "position", name="uq_screening_question_position"),
    )

    op.create_table(
        "screening_answers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("application_id", sa.Uuid(), nullable=False),
        sa.Column("question_id", sa.Uuid(), nullable=False),
        sa.Column("answer", sa.Text(), nullable=False),
        sa.Column("answered_by", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_screening_answers_org"),
        sa.ForeignKeyConstraint(["organization_id", "application_id"], ["applications.organization_id", "applications.id"], name="fk_screening_answers_application"),
        sa.ForeignKeyConstraint(["organization_id", "question_id"], ["screening_questions.organization_id", "screening_questions.id"], name="fk_screening_answers_question"),
        sa.ForeignKeyConstraint(["organization_id", "answered_by"], ["users.organization_id", "users.id"], name="fk_screening_answers_user"),
        sa.PrimaryKeyConstraint("id", name="pk_screening_answers"),
        sa.UniqueConstraint("organization_id", "application_id", "question_id", name="uq_screening_answer"),
    )

    op.create_table(
        "recruiter_tasks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("application_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("assigned_to", sa.Uuid(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(30), server_default=sa.text("'open'"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_recruiter_tasks_org"),
        sa.ForeignKeyConstraint(["organization_id", "application_id"], ["applications.organization_id", "applications.id"], name="fk_recruiter_tasks_application"),
        sa.ForeignKeyConstraint(["organization_id", "assigned_to"], ["users.organization_id", "users.id"], name="fk_recruiter_tasks_assignee"),
        sa.ForeignKeyConstraint(["organization_id", "created_by"], ["users.organization_id", "users.id"], name="fk_recruiter_tasks_creator"),
        sa.PrimaryKeyConstraint("id", name="pk_recruiter_tasks"),
    )
    op.create_index("ix_recruiter_tasks_org_assigned_due", "recruiter_tasks", ["organization_id", "assigned_to", "due_at"])

    op.create_table(
        "interviews",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("application_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("scheduled_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("scheduled_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("mode", sa.String(30), server_default=sa.text("'online'"), nullable=False),
        sa.Column("location_or_link", sa.Text(), nullable=True),
        sa.Column("interviewer_ids", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("agenda", sa.Text(), nullable=True),
        sa.Column("status", sa.String(30), server_default=sa.text("'scheduled'"), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_interviews_org"),
        sa.ForeignKeyConstraint(["organization_id", "application_id"], ["applications.organization_id", "applications.id"], name="fk_interviews_application"),
        sa.ForeignKeyConstraint(["organization_id", "created_by"], ["users.organization_id", "users.id"], name="fk_interviews_creator"),
        sa.PrimaryKeyConstraint("id", name="pk_interviews"),
        sa.UniqueConstraint("organization_id", "id", name="uq_interviews_org_id"),
    )
    op.create_index("ix_interviews_org_application_start", "interviews", ["organization_id", "application_id", "scheduled_start"])

    op.create_table(
        "interview_feedback",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("interview_id", sa.Uuid(), nullable=False),
        sa.Column("reviewer_id", sa.Uuid(), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("recommendation", sa.String(30), nullable=False),
        sa.Column("feedback", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_interview_feedback_org"),
        sa.ForeignKeyConstraint(["organization_id", "interview_id"], ["interviews.organization_id", "interviews.id"], name="fk_interview_feedback_interview"),
        sa.ForeignKeyConstraint(["organization_id", "reviewer_id"], ["users.organization_id", "users.id"], name="fk_interview_feedback_reviewer"),
        sa.PrimaryKeyConstraint("id", name="pk_interview_feedback"),
    )

    bind = op.get_bind()
    default_stages = [
        ("New", "applied", 1, False),
        ("Sourcing", "sourcing", 2, False),
        ("Screening", "screening", 3, False),
        ("Under Review", "under_review", 4, False),
        ("Shortlisted", "shortlisted", 5, False),
        ("Shared with Department", "shared_with_department", 6, False),
        ("Interview", "interview", 7, False),
        ("On Hold", "on_hold", 8, False),
        ("Selected", "hired", 9, True),
        ("Rejected", "rejected", 10, True),
    ]
    organizations = bind.execute(sa.text("SELECT id FROM organizations")).scalars()
    for organization_id in organizations:
        pipeline_id = uuid.uuid4()
        bind.execute(sa.text("""
            INSERT INTO recruitment_pipelines (id, organization_id, vacancy_id, name, is_active)
            VALUES (:id, :organization_id, NULL, 'Standard Recruitment Pipeline', true)
        """), {"id": pipeline_id, "organization_id": organization_id})
        for name, slug, position, terminal in default_stages:
            bind.execute(sa.text("""
                INSERT INTO recruitment_pipeline_stages
                (id, organization_id, pipeline_id, name, slug, position, is_terminal)
                VALUES (:id, :organization_id, :pipeline_id, :name, :slug, :position, :terminal)
            """), {"id": uuid.uuid4(), "organization_id": organization_id,
                   "pipeline_id": pipeline_id, "name": name, "slug": slug,
                   "position": position, "terminal": terminal})


def downgrade() -> None:
    op.drop_table("interview_feedback")
    op.drop_index("ix_interviews_org_application_start", table_name="interviews")
    op.drop_table("interviews")
    op.drop_index("ix_recruiter_tasks_org_assigned_due", table_name="recruiter_tasks")
    op.drop_table("recruiter_tasks")
    op.drop_table("screening_answers")
    op.drop_table("screening_questions")
    op.drop_table("application_assignments")
    op.drop_index("ix_application_stage_history_org_application", table_name="application_stage_history")
    op.drop_table("application_stage_history")
    op.drop_table("recruitment_pipeline_stages")
    op.drop_index("ix_recruitment_pipelines_org_vacancy", table_name="recruitment_pipelines")
    op.drop_table("recruitment_pipelines")
    op.drop_constraint("uq_applications_organization_id", "applications", type_="unique")
