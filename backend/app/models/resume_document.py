import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ResumeDocument(Base):
    __tablename__ = "resume_documents"

    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_resume_documents_organization_id",
        ),
        Index("ix_resume_documents_org_candidate_checksum", "organization_id", "candidate_id", "checksum_sha256"),
        Index("ix_resume_documents_org_candidate_version", "organization_id", "candidate_id", "version_number"),
        ForeignKeyConstraint(
            ["organization_id", "candidate_id"],
            ["candidates.organization_id", "candidates.id"],
            name="fk_resume_documents_candidate",
        ),
        ForeignKeyConstraint(
            ["organization_id", "uploaded_by"],
            ["users.organization_id", "users.id"],
            name="fk_resume_documents_uploaded_by",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )

    original_filename: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    storage_key: Mapped[str] = mapped_column(
        String(500), nullable=False
    )

    mime_type: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    file_size_bytes: Mapped[int] = mapped_column(
        BigInteger, nullable=False
    )

    checksum_sha256: Mapped[str] = mapped_column(
        String(64), nullable=False
    )

    version_number: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1
    )

    processing_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="pending"
    )

    uploaded_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )

    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
