
import uuid

from sqlalchemy import (
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Vacancy(Base, TimestampMixin):
    __tablename__ = "vacancies"

    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_vacancies_organization_id",
        ),
        Index("ix_vacancies_org_status_created", "organization_id", "status", "created_at"),
        ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_vacancies_organization",
        ),
        ForeignKeyConstraint(
            ["organization_id", "department_id"],
            ["departments.organization_id", "departments.id"],
            name="fk_vacancies_department",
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

    department_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    experience_min_months: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    experience_max_months: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="draft",
    )
