
import uuid

from sqlalchemy import (
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Candidate(Base, TimestampMixin):
    __tablename__ = "candidates"

    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_candidates_organization_id",
        ),
        Index("ix_candidates_org_created_at", "organization_id", "created_at"),
        ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_candidates_organization",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    full_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    email: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    phone: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    total_experience_months: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    highest_qualification: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    current_company: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
    )

    source: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
