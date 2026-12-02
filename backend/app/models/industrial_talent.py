import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKeyConstraint, Index, Integer, Numeric, String, Text, UniqueConstraint, Uuid, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class RecruitmentRequirement(Base, TimestampMixin):
    __tablename__ = "department_recruitment_requirements"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_requirements_organization_id"),
        Index("ix_requirements_org_department_status", "organization_id", "department_id", "status"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_requirements_organization"),
        ForeignKeyConstraint(["organization_id", "department_id"], ["departments.organization_id", "departments.id"], name="fk_requirements_department"),
        ForeignKeyConstraint(["organization_id", "plant_id"], ["plants.organization_id", "plants.id"], name="fk_requirements_plant"),
        ForeignKeyConstraint(["organization_id", "created_by"], ["users.organization_id", "users.id"], name="fk_requirements_created_by"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    department_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    plant_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    job_role: Mapped[str | None] = mapped_column(String(200), nullable=True)
    number_of_positions: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default=text("1"))
    experience_min_months: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    experience_max_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft", server_default=text("'draft'"))
    definition: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default=text("1"))


class RequirementVersion(Base):
    __tablename__ = "requirement_versions"
    __table_args__ = (
        UniqueConstraint("organization_id", "requirement_id", "version", name="uq_requirement_version"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_requirement_versions_organization"),
        ForeignKeyConstraint(["organization_id", "requirement_id"], ["department_recruitment_requirements.organization_id", "department_recruitment_requirements.id"], name="fk_requirement_versions_requirement"),
        ForeignKeyConstraint(["organization_id", "created_by"], ["users.organization_id", "users.id"], name="fk_requirement_versions_created_by"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    requirement_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    definition: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class CandidateRequirementEvaluation(Base, TimestampMixin):
    __tablename__ = "candidate_requirement_evaluations"
    __table_args__ = (
        UniqueConstraint("organization_id", "requirement_id", "candidate_id", "version", name="uq_candidate_requirement_evaluation"),
        Index("ix_evaluations_org_category_score", "organization_id", "match_category", "match_score"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_evaluations_organization"),
        ForeignKeyConstraint(["organization_id", "requirement_id"], ["department_recruitment_requirements.organization_id", "department_recruitment_requirements.id"], name="fk_evaluations_requirement"),
        ForeignKeyConstraint(["organization_id", "candidate_id"], ["candidates.organization_id", "candidates.id"], name="fk_evaluations_candidate"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    requirement_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    candidate_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    resume_document_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    match_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    match_category: Mapped[str] = mapped_column(String(80), nullable=False)
    mandatory_results: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    preferred_results: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    explanation: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    evidence: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))


class DepartmentCandidateShortlist(Base, TimestampMixin):
    __tablename__ = "department_candidate_shortlists"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_shortlists_organization_id"),
        UniqueConstraint("organization_id", "requirement_id", "candidate_id", "active", name="uq_active_shortlist_candidate_requirement"),
        Index("ix_shortlists_org_requirement_stage", "organization_id", "requirement_id", "stage"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_shortlists_organization"),
        ForeignKeyConstraint(["organization_id", "requirement_id"], ["department_recruitment_requirements.organization_id", "department_recruitment_requirements.id"], name="fk_shortlists_requirement"),
        ForeignKeyConstraint(["organization_id", "candidate_id"], ["candidates.organization_id", "candidates.id"], name="fk_shortlists_candidate"),
        ForeignKeyConstraint(["organization_id", "assigned_to"], ["users.organization_id", "users.id"], name="fk_shortlists_assigned_to"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    requirement_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    candidate_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    stage: Mapped[str] = mapped_column(String(40), nullable=False, default="Discovered")
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class ShortlistStageHistory(Base):
    __tablename__ = "shortlist_stage_history"
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_shortlist_history_organization"),
        ForeignKeyConstraint(["organization_id", "shortlist_id"], ["department_candidate_shortlists.organization_id", "department_candidate_shortlists.id"], name="fk_shortlist_history_shortlist"),
        ForeignKeyConstraint(["organization_id", "changed_by"], ["users.organization_id", "users.id"], name="fk_shortlist_history_user"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    shortlist_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    from_stage: Mapped[str | None] = mapped_column(String(40), nullable=True)
    to_stage: Mapped[str] = mapped_column(String(40), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_by: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    changed_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())


class DepartmentManagerReview(Base, TimestampMixin):
    __tablename__ = "department_manager_reviews"
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_manager_reviews_organization"),
        ForeignKeyConstraint(["organization_id", "requirement_id"], ["department_recruitment_requirements.organization_id", "department_recruitment_requirements.id"], name="fk_manager_reviews_requirement"),
        ForeignKeyConstraint(["organization_id", "candidate_id"], ["candidates.organization_id", "candidates.id"], name="fk_manager_reviews_candidate"),
        ForeignKeyConstraint(["organization_id", "reviewer_id"], ["users.organization_id", "users.id"], name="fk_manager_reviews_reviewer"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    requirement_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    candidate_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    reviewer_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    decision: Mapped[str] = mapped_column(String(40), nullable=False)
    feedback: Mapped[str] = mapped_column(Text, nullable=False)


class DepartmentManagerAssignment(Base, TimestampMixin):
    __tablename__ = "department_manager_assignments"
    __table_args__ = (
        UniqueConstraint("organization_id", "department_id", "user_id", name="uq_department_manager_assignment"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_department_manager_assignments_organization"),
        ForeignKeyConstraint(["organization_id", "department_id"], ["departments.organization_id", "departments.id"], name="fk_department_manager_assignments_department"),
        ForeignKeyConstraint(["organization_id", "user_id"], ["users.organization_id", "users.id"], name="fk_department_manager_assignments_user"),
        ForeignKeyConstraint(["organization_id", "assigned_by"], ["users.organization_id", "users.id"], name="fk_department_manager_assignments_assigned_by"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    department_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    assigned_by: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
