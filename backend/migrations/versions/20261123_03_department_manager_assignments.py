"""Add explicit department manager assignments.

Revision ID: 20261123_03
Revises: 20261123_02
"""
import sqlalchemy as sa
from alembic import op

revision = "20261123_03"
down_revision = "20261123_02"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "department_manager_assignments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("department_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("assigned_by", sa.Uuid(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_department_manager_assignments_organization"),
        sa.ForeignKeyConstraint(["organization_id", "department_id"], ["departments.organization_id", "departments.id"], name="fk_department_manager_assignments_department"),
        sa.ForeignKeyConstraint(["organization_id", "user_id"], ["users.organization_id", "users.id"], name="fk_department_manager_assignments_user"),
        sa.ForeignKeyConstraint(["organization_id", "assigned_by"], ["users.organization_id", "users.id"], name="fk_department_manager_assignments_assigned_by"),
        sa.PrimaryKeyConstraint("id", name="pk_department_manager_assignments"),
        sa.UniqueConstraint("organization_id", "department_id", "user_id", name="uq_department_manager_assignment"),
    )
    op.create_index(
        "ix_department_manager_assignments_org_active",
        "department_manager_assignments",
        ["organization_id", "is_active"],
    )


def downgrade() -> None:
    op.drop_index("ix_department_manager_assignments_org_active", table_name="department_manager_assignments")
    op.drop_table("department_manager_assignments")
