
import uuid

from sqlalchemy import (
    DateTime,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Application(Base):
    __tablename__ = "applications"

    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_applications_organization_id",
        ),
        UniqueConstraint(
            "organization_id",
            "candidate_id",
            "vacancy_id",
            name="uq_applications_candidate_vacancy",
        ),
        Index("ix_applications_org_applied_at", "organization_id", "applied_at"),
        Index("ix_applications_org_vacancy_status", "organization_id", "vacancy_id", "status"),
        ForeignKeyConstraint(
            ["organization_id", "candidate_id"],
            ["candidates.organization_id", "candidates.id"],
            name="fk_applications_candidate",
        ),
        ForeignKeyConstraint(
            ["organization_id", "vacancy_id"],
            ["vacancies.organization_id", "vacancies.id"],
            name="fk_applications_vacancy",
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

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    vacancy_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        default="applied",
    )

    applied_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
