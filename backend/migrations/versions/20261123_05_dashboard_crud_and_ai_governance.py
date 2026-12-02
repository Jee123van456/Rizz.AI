"""Add dashboard administration entities and AI conversation governance.

Revision ID: 20261123_05
Revises: 20261123_04
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261123_05"
down_revision = "20261123_04"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ai_conversations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(200), server_default=sa.text("'Rizz Agents'"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_ai_conversations_org"),
        sa.ForeignKeyConstraint(["organization_id", "owner_user_id"], ["users.organization_id", "users.id"], name="fk_ai_conversations_owner"),
        sa.PrimaryKeyConstraint("id", name="pk_ai_conversations"),
        sa.UniqueConstraint("organization_id", "id", name="uq_ai_conversations_org_id"),
    )
    op.create_index("ix_ai_conversations_org_owner", "ai_conversations", ["organization_id", "owner_user_id"])

    op.create_table(
        "ai_messages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("structured_data", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_ai_messages_org"),
        sa.ForeignKeyConstraint(["organization_id", "conversation_id"], ["ai_conversations.organization_id", "ai_conversations.id"], name="fk_ai_messages_conversation"),
        sa.ForeignKeyConstraint(["organization_id", "user_id"], ["users.organization_id", "users.id"], name="fk_ai_messages_user"),
        sa.PrimaryKeyConstraint("id", name="pk_ai_messages"),
    )
    op.create_index("ix_ai_messages_org_conversation", "ai_messages", ["organization_id", "conversation_id"])

    op.create_table(
        "ai_tool_executions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("tool_name", sa.String(100), nullable=False),
        sa.Column("input_data", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("output_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("confirmation_required", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_ai_tool_executions_org"),
        sa.ForeignKeyConstraint(["organization_id", "conversation_id"], ["ai_conversations.organization_id", "ai_conversations.id"], name="fk_ai_tool_executions_conversation"),
        sa.ForeignKeyConstraint(["organization_id", "user_id"], ["users.organization_id", "users.id"], name="fk_ai_tool_executions_user"),
        sa.PrimaryKeyConstraint("id", name="pk_ai_tool_executions"),
    )
    op.create_index("ix_ai_tool_executions_org_conversation", "ai_tool_executions", ["organization_id", "conversation_id"])


def downgrade() -> None:
    op.drop_index("ix_ai_tool_executions_org_conversation", table_name="ai_tool_executions")
    op.drop_table("ai_tool_executions")
    op.drop_index("ix_ai_messages_org_conversation", table_name="ai_messages")
    op.drop_table("ai_messages")
    op.drop_index("ix_ai_conversations_org_owner", table_name="ai_conversations")
    op.drop_table("ai_conversations")
