import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKeyConstraint, Index, Integer, String, Text, UniqueConstraint, Uuid, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class RecruitmentPipeline(Base, TimestampMixin):
    __tablename__ = "recruitment_pipelines"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_recruitment_pipelines_org_id"),
        Index("ix_recruitment_pipelines_org_vacancy", "organization_id", "vacancy_id"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_recruitment_pipelines_org"),
        ForeignKeyConstraint(["organization_id", "vacancy_id"], ["vacancies.organization_id", "vacancies.id"], name="fk_recruitment_pipelines_vacancy"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    vacancy_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))


class PipelineStage(Base, TimestampMixin):
    __tablename__ = "recruitment_pipeline_stages"
    __table_args__ = (
        UniqueConstraint("organization_id", "pipeline_id", "slug", name="uq_pipeline_stage_slug"),
        UniqueConstraint("organization_id", "pipeline_id", "position", name="uq_pipeline_stage_position"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_pipeline_stages_org"),
        ForeignKeyConstraint(["organization_id", "pipeline_id"], ["recruitment_pipelines.organization_id", "recruitment_pipelines.id"], name="fk_pipeline_stages_pipeline"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    pipeline_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    is_terminal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))


class ApplicationStageHistory(Base):
    __tablename__ = "application_stage_history"
    __table_args__ = (
        Index("ix_application_stage_history_org_application", "organization_id", "application_id"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_application_stage_history_org"),
        ForeignKeyConstraint(["organization_id", "application_id"], ["applications.organization_id", "applications.id"], name="fk_application_stage_history_application"),
        ForeignKeyConstraint(["organization_id", "changed_by"], ["users.organization_id", "users.id"], name="fk_application_stage_history_user"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    application_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    from_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    to_status: Mapped[str] = mapped_column(String(40), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_by: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class ApplicationAssignment(Base, TimestampMixin):
    __tablename__ = "application_assignments"
    __table_args__ = (
        UniqueConstraint("organization_id", "application_id", "recruiter_id", name="uq_application_recruiter_assignment"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_application_assignments_org"),
        ForeignKeyConstraint(["organization_id", "application_id"], ["applications.organization_id", "applications.id"], name="fk_application_assignments_application"),
        ForeignKeyConstraint(["organization_id", "recruiter_id"], ["users.organization_id", "users.id"], name="fk_application_assignments_recruiter"),
        ForeignKeyConstraint(["organization_id", "assigned_by"], ["users.organization_id", "users.id"], name="fk_application_assignments_assigned_by"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    application_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    recruiter_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    assigned_by: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))


class ScreeningQuestion(Base, TimestampMixin):
    __tablename__ = "screening_questions"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_screening_questions_org_id"),
        UniqueConstraint("organization_id", "vacancy_id", "position", name="uq_screening_question_position"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_screening_questions_org"),
        ForeignKeyConstraint(["organization_id", "vacancy_id"], ["vacancies.organization_id", "vacancies.id"], name="fk_screening_questions_vacancy"),
        ForeignKeyConstraint(["organization_id", "created_by"], ["users.organization_id", "users.id"], name="fk_screening_questions_creator"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    vacancy_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)


class ScreeningAnswer(Base, TimestampMixin):
    __tablename__ = "screening_answers"
    __table_args__ = (
        UniqueConstraint("organization_id", "application_id", "question_id", name="uq_screening_answer"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_screening_answers_org"),
        ForeignKeyConstraint(["organization_id", "application_id"], ["applications.organization_id", "applications.id"], name="fk_screening_answers_application"),
        ForeignKeyConstraint(["organization_id", "question_id"], ["screening_questions.organization_id", "screening_questions.id"], name="fk_screening_answers_question"),
        ForeignKeyConstraint(["organization_id", "answered_by"], ["users.organization_id", "users.id"], name="fk_screening_answers_user"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    application_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    question_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    answered_by: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)


class RecruiterTask(Base, TimestampMixin):
    __tablename__ = "recruiter_tasks"
    __table_args__ = (
        Index("ix_recruiter_tasks_org_assigned_due", "organization_id", "assigned_to", "due_at"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_recruiter_tasks_org"),
        ForeignKeyConstraint(["organization_id", "application_id"], ["applications.organization_id", "applications.id"], name="fk_recruiter_tasks_application"),
        ForeignKeyConstraint(["organization_id", "assigned_to"], ["users.organization_id", "users.id"], name="fk_recruiter_tasks_assignee"),
        ForeignKeyConstraint(["organization_id", "created_by"], ["users.organization_id", "users.id"], name="fk_recruiter_tasks_creator"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    application_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    assigned_to: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="open", server_default=text("'open'"))


class Interview(Base, TimestampMixin):
    __tablename__ = "interviews"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_interviews_org_id"),
        Index("ix_interviews_org_application_start", "organization_id", "application_id", "scheduled_start"),
        ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_interviews_org"),
        ForeignKeyConstraint(["organization_id", "application_id"], ["applications.organization_id", "applications.id"], name="fk_interviews_application"),
        ForeignKeyConstraint(["organization_id", "created_by"], ["users.organization_id", "users.id"], name="fk_interviews_creator"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    application_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    scheduled_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    scheduled_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    mode: Mapped[str] = mapped_column(String(30), nullable=False, default="online")
    location_or_link: Mapped[str | None] = mapped_column(Text, nullable=True)
    interviewer_ids: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    agenda: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="scheduled", server_default=text("'scheduled'"))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)


class InterviewFeedback(Base, TimestampMixin):
    __tablename__ = "interview_feedback"
    __table_args__ = (
        ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_interview_feedback_org"),
        ForeignKeyConstraint(["organization_id", "interview_id"], ["interviews.organization_id", "interviews.id"], name="fk_interview_feedback_interview"),
        ForeignKeyConstraint(["organization_id", "reviewer_id"], ["users.organization_id", "users.id"], name="fk_interview_feedback_reviewer"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    interview_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    reviewer_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    recommendation: Mapped[str] = mapped_column(String(30), nullable=False)
    feedback: Mapped[str] = mapped_column(Text, nullable=False)
