"""Persist personal and shared Command Center layouts.

Revision ID: 20261122_01
Revises: 20261120_01
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261122_01"
down_revision = "20261120_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "dashboard_views",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("is_shared", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("widgets", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("filters", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_dashboard_views_organization"),
        sa.ForeignKeyConstraint(["organization_id", "owner_user_id"], ["users.organization_id", "users.id"], name="fk_dashboard_views_owner"),
        sa.PrimaryKeyConstraint("id", name="pk_dashboard_views"),
    )
    op.create_index("ix_dashboard_views_org_shared", "dashboard_views", ["organization_id", "is_shared"])


def downgrade() -> None:
    op.drop_index("ix_dashboard_views_org_shared", table_name="dashboard_views")
    op.drop_table("dashboard_views")
