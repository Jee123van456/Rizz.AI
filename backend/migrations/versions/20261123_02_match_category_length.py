"""Allow descriptive industrial match categories.

Revision ID: 20261123_02
Revises: 20261123_01
"""
import sqlalchemy as sa
from alembic import op

revision = "20261123_02"
down_revision = "20261123_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "candidate_requirement_evaluations",
        "match_category",
        existing_type=sa.String(40),
        type_=sa.String(80),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "candidate_requirement_evaluations",
        "match_category",
        existing_type=sa.String(80),
        type_=sa.String(40),
        existing_nullable=False,
    )
