"""Recruitment ATS operations integrated with existing candidates, vacancies and applications."""
# ruff: noqa: B008

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.api.auth import require_permission
from app.db.dependencies import get_db
from app.models import (
    Application,
    ApplicationAssignment,
    ApplicationStageHistory,
    AuditLog,
    Candidate,
    CandidateNote,
    Interview,
    InterviewFeedback,
    PipelineStage,
    RecruiterTask,
    RecruitmentPipeline,
    ScreeningAnswer,
    ScreeningQuestion,
    User,
    Vacancy,
)

router = APIRouter(prefix="/api/ats", tags=["recruitment ats operations"])


class PipelinePayload(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    vacancy_id: uuid.UUID | None = None
    stages: list[dict] = Field(default_factory=list)


class AssignmentPayload(BaseModel):
    recruiter_id: uuid.UUID
    is_active: bool = True


class NotePayload(BaseModel):
    note: str = Field(min_length=1, max_length=5000)


class TaskPayload(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    assigned_to: uuid.UUID
    due_at: datetime | None = None


class TaskStatusPayload(BaseModel):
    status: str = Field(pattern="^(open|in_progress|done|cancelled)$")


class ScreeningQuestionPayload(BaseModel):
    question: str = Field(min_length=1, max_length=5000)
    required: bool = False


class ScreeningAnswerPayload(BaseModel):
    question_id: uuid.UUID
    answer: str = Field(min_length=1, max_length=5000)


class InterviewPayload(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    scheduled_start: datetime
    scheduled_end: datetime
    mode: str = Field(default="online", pattern="^(online|onsite|phone)$")
    location_or_link: str | None = Field(default=None, max_length=2000)
    interviewer_ids: list[uuid.UUID] = Field(default_factory=list)
    agenda: str | None = Field(default=None, max_length=5000)


class InterviewFeedbackPayload(BaseModel):
    rating: int = Field(ge=1, le=5)
    recommendation: str = Field(pattern="^(strong_hire|hire|hold|no_hire)$")
    feedback: str = Field(min_length=1, max_length=5000)


def _application(db: Session, organization_id: uuid.UUID, application_id: uuid.UUID) -> Application:
    row = db.scalar(select(Application).where(Application.id == application_id,
                                               Application.organization_id == organization_id))
    if not row:
        raise HTTPException(status_code=404, detail="Application not found")
    return row


@router.get("/pipelines")
def list_pipelines(
    vacancy_id: uuid.UUID | None = None,
    user: User = Depends(require_permission("vacancies.read")),
    db: Session = Depends(get_db),
):
    stmt = select(RecruitmentPipeline).where(RecruitmentPipeline.organization_id == user.organization_id,
                                              RecruitmentPipeline.is_active.is_(True))
    if vacancy_id:
        stmt = stmt.where((RecruitmentPipeline.vacancy_id == vacancy_id) |
                          (RecruitmentPipeline.vacancy_id.is_(None)))
    pipelines = db.scalars(stmt.order_by(RecruitmentPipeline.created_at)).all()
    result = []
    for pipeline in pipelines:
        stages = db.scalars(select(PipelineStage).where(
            PipelineStage.organization_id == user.organization_id,
            PipelineStage.pipeline_id == pipeline.id,
        ).order_by(PipelineStage.position)).all()
        result.append({
            "id": pipeline.id,
            "vacancy_id": pipeline.vacancy_id,
            "name": pipeline.name,
            "stages": [{"id": stage.id, "name": stage.name, "slug": stage.slug,
                        "position": stage.position, "is_terminal": stage.is_terminal}
                       for stage in stages],
        })
    return result


@router.post("/pipelines", status_code=201)
def create_pipeline(
    payload: PipelinePayload,
    user: User = Depends(require_permission("applications.manage")),
    db: Session = Depends(get_db),
):
    if payload.vacancy_id:
        vacancy = db.scalar(select(Vacancy.id).where(
            Vacancy.id == payload.vacancy_id,
            Vacancy.organization_id == user.organization_id,
        ))
        if not vacancy:
            raise HTTPException(status_code=404, detail="Vacancy not found")
    pipeline = RecruitmentPipeline(organization_id=user.organization_id,
                                   vacancy_id=payload.vacancy_id, name=payload.name)
    db.add(pipeline)
    db.flush()
    stages = payload.stages
    if not stages:
        stages = [
            {"name": "New", "slug": "applied", "position": 1, "is_terminal": False},
            {"name": "Sourcing", "slug": "sourcing", "position": 2, "is_terminal": False},
            {"name": "Screening", "slug": "screening", "position": 3, "is_terminal": False},
            {"name": "Under Review", "slug": "under_review", "position": 4, "is_terminal": False},
            {"name": "Shortlisted", "slug": "shortlisted", "position": 5, "is_terminal": False},
            {"name": "Interview", "slug": "interview", "position": 6, "is_terminal": False},
            {"name": "Selected", "slug": "hired", "position": 7, "is_terminal": True},
            {"name": "Rejected", "slug": "rejected", "position": 8, "is_terminal": True},
        ]
    seen_positions = set()
    seen_slugs = set()
    for stage in stages:
        name = str(stage.get("name", "")).strip()
        slug = str(stage.get("slug", "")).strip().lower().replace(" ", "_")
        position = int(stage.get("position", 0))
        if not name or not slug or position < 1 or position in seen_positions or slug in seen_slugs:
            raise HTTPException(status_code=422, detail="Pipeline stages require unique positive positions and slugs")
        seen_positions.add(position)
        seen_slugs.add(slug)
        db.add(PipelineStage(organization_id=user.organization_id, pipeline_id=pipeline.id,
                             name=name, slug=slug, position=position,
                             is_terminal=bool(stage.get("is_terminal", False))))
    db.flush()
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id,
                    action="ats.pipeline_created", entity_type="recruitment_pipeline",
                    entity_id=pipeline.id, after_data={"name": pipeline.name, "vacancy_id": str(payload.vacancy_id) if payload.vacancy_id else None}))
    db.commit()
    db.refresh(pipeline)
    return {"id": pipeline.id, "vacancy_id": pipeline.vacancy_id, "name": pipeline.name}


@router.post("/applications/{application_id}/assignment")
def assign_application(
    application_id: uuid.UUID,
    payload: AssignmentPayload,
    user: User = Depends(require_permission("applications.manage")),
    db: Session = Depends(get_db),
):
    application = _application(db, user.organization_id, application_id)
    recruiter = db.scalar(select(User).where(User.id == payload.recruiter_id,
                                              User.organization_id == user.organization_id,
                                              User.is_active.is_(True)))
    if not recruiter:
        raise HTTPException(status_code=404, detail="Active recruiter not found")
    assignment = db.scalar(select(ApplicationAssignment).where(
        ApplicationAssignment.organization_id == user.organization_id,
        ApplicationAssignment.application_id == application.id,
        ApplicationAssignment.recruiter_id == recruiter.id,
    ))
    if assignment:
        assignment.is_active = payload.is_active
    else:
        assignment = ApplicationAssignment(organization_id=user.organization_id,
                                           application_id=application.id,
                                           recruiter_id=recruiter.id,
                                           assigned_by=user.id,
                                           is_active=payload.is_active)
        db.add(assignment)
    db.flush()
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id,
                    action="ats.application_assigned", entity_type="application",
                    entity_id=application.id,
                    after_data={"recruiter_id": str(recruiter.id), "is_active": payload.is_active}))
    db.commit()
    return {"id": assignment.id, "application_id": application.id,
            "recruiter_id": recruiter.id, "is_active": assignment.is_active}


@router.get("/applications/{application_id}/operations")
def application_operations(
    application_id: uuid.UUID,
    user: User = Depends(require_permission("applications.manage")),
    db: Session = Depends(get_db),
):
    application = _application(db, user.organization_id, application_id)
    history = db.scalars(select(ApplicationStageHistory).where(
        ApplicationStageHistory.organization_id == user.organization_id,
        ApplicationStageHistory.application_id == application.id,
    ).order_by(ApplicationStageHistory.changed_at.desc())).all()
    assignments = db.execute(
        select(ApplicationAssignment, User.full_name)
        .join(User, and_(User.id == ApplicationAssignment.recruiter_id,
                         User.organization_id == ApplicationAssignment.organization_id))
        .where(ApplicationAssignment.organization_id == user.organization_id,
               ApplicationAssignment.application_id == application.id,
               ApplicationAssignment.is_active.is_(True))
    ).all()
    tasks = db.scalars(select(RecruiterTask).where(
        RecruiterTask.organization_id == user.organization_id,
        RecruiterTask.application_id == application.id,
    ).order_by(RecruiterTask.due_at.asc().nullslast(), RecruiterTask.created_at.desc())).all()
    interviews = db.scalars(select(Interview).where(
        Interview.organization_id == user.organization_id,
        Interview.application_id == application.id,
    ).order_by(Interview.scheduled_start.desc())).all()
    notes = db.scalars(select(CandidateNote).where(
        CandidateNote.organization_id == user.organization_id,
        CandidateNote.candidate_id == application.candidate_id,
    ).order_by(CandidateNote.created_at.desc())).all()
    return {
        "application_id": application.id,
        "current_status": application.status,
        "history": [{"id": row.id, "from_status": row.from_status, "to_status": row.to_status,
                     "reason": row.reason, "changed_by": row.changed_by, "changed_at": row.changed_at}
                    for row in history],
        "assignments": [{"id": row.id, "recruiter_id": row.recruiter_id,
                         "recruiter_name": name, "is_active": row.is_active}
                        for row, name in assignments],
        "tasks": [{"id": row.id, "title": row.title, "description": row.description,
                   "assigned_to": row.assigned_to, "due_at": row.due_at, "status": row.status}
                  for row in tasks],
        "interviews": [{"id": row.id, "title": row.title, "scheduled_start": row.scheduled_start,
                        "scheduled_end": row.scheduled_end, "mode": row.mode,
                        "location_or_link": row.location_or_link, "status": row.status,
                        "interviewer_ids": row.interviewer_ids}
                       for row in interviews],
        "notes": [{"id": row.id, "note": row.note, "created_by": row.created_by,
                   "created_at": row.created_at} for row in notes],
    }


@router.post("/applications/{application_id}/notes", status_code=201)
def add_candidate_note(
    application_id: uuid.UUID,
    payload: NotePayload,
    user: User = Depends(require_permission("applications.manage")),
    db: Session = Depends(get_db),
):
    application = _application(db, user.organization_id, application_id)
    note = CandidateNote(organization_id=user.organization_id, candidate_id=application.candidate_id,
                         created_by=user.id, note=payload.note)
    db.add(note)
    db.flush()
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id,
                    action="ats.candidate_note_created", entity_type="candidate_note",
                    entity_id=note.id, after_data={"application_id": str(application.id)}))
    db.commit()
    db.refresh(note)
    return {"id": note.id, "note": note.note, "created_at": note.created_at}


@router.post("/applications/{application_id}/tasks", status_code=201)
def create_task(
    application_id: uuid.UUID,
    payload: TaskPayload,
    user: User = Depends(require_permission("applications.manage")),
    db: Session = Depends(get_db),
):
    application = _application(db, user.organization_id, application_id)
    assignee = db.scalar(select(User.id).where(User.id == payload.assigned_to,
                                               User.organization_id == user.organization_id,
                                               User.is_active.is_(True)))
    if not assignee:
        raise HTTPException(status_code=404, detail="Active assignee not found")
    task = RecruiterTask(organization_id=user.organization_id, application_id=application.id,
                         title=payload.title, description=payload.description,
                         assigned_to=payload.assigned_to, created_by=user.id,
                         due_at=payload.due_at, status="open")
    db.add(task)
    db.flush()
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id,
                    action="ats.task_created", entity_type="recruiter_task",
                    entity_id=task.id, after_data={"application_id": str(application.id), "title": task.title}))
    db.commit()
    db.refresh(task)
    return {"id": task.id, "title": task.title, "assigned_to": task.assigned_to,
            "due_at": task.due_at, "status": task.status}


@router.patch("/tasks/{task_id}")
def update_task(
    task_id: uuid.UUID,
    payload: TaskStatusPayload,
    user: User = Depends(require_permission("applications.manage")),
    db: Session = Depends(get_db),
):
    task = db.scalar(select(RecruiterTask).where(RecruiterTask.id == task_id,
                                                  RecruiterTask.organization_id == user.organization_id))
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    task.status = payload.status
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id,
                    action="ats.task_status_changed", entity_type="recruiter_task",
                    entity_id=task.id, after_data={"status": task.status}))
    db.commit()
    return {"id": task.id, "status": task.status}


@router.get("/vacancies/{vacancy_id}/screening")
def list_screening_questions(
    vacancy_id: uuid.UUID,
    user: User = Depends(require_permission("vacancies.read")),
    db: Session = Depends(get_db),
):
    questions = db.scalars(select(ScreeningQuestion).where(
        ScreeningQuestion.organization_id == user.organization_id,
        ScreeningQuestion.vacancy_id == vacancy_id,
    ).order_by(ScreeningQuestion.position)).all()
    return [{"id": row.id, "question": row.question, "position": row.position,
             "required": row.required} for row in questions]


@router.post("/vacancies/{vacancy_id}/screening", status_code=201)
def add_screening_question(
    vacancy_id: uuid.UUID,
    payload: ScreeningQuestionPayload,
    user: User = Depends(require_permission("vacancies.manage")),
    db: Session = Depends(get_db),
):
    position = (db.scalar(select(func.max(ScreeningQuestion.position)).where(
        ScreeningQuestion.organization_id == user.organization_id,
        ScreeningQuestion.vacancy_id == vacancy_id,
    )) or 0) + 1
    question = ScreeningQuestion(organization_id=user.organization_id, vacancy_id=vacancy_id,
                                 question=payload.question, position=position,
                                 required=payload.required, created_by=user.id)
    db.add(question)
    db.flush()
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id,
                    action="ats.screening_question_created", entity_type="screening_question",
                    entity_id=question.id, after_data={"vacancy_id": str(vacancy_id)}))
    db.commit()
    db.refresh(question)
    return {"id": question.id, "question": question.question,
            "position": question.position, "required": question.required}


@router.post("/applications/{application_id}/screening", status_code=201)
def answer_screening_question(
    application_id: uuid.UUID,
    payload: ScreeningAnswerPayload,
    user: User = Depends(require_permission("applications.manage")),
    db: Session = Depends(get_db),
):
    application = _application(db, user.organization_id, application_id)
    question = db.scalar(select(ScreeningQuestion).where(
        ScreeningQuestion.id == payload.question_id,
        ScreeningQuestion.organization_id == user.organization_id,
    ))
    if not question:
        raise HTTPException(status_code=404, detail="Screening question not found")
    answer = db.scalar(select(ScreeningAnswer).where(
        ScreeningAnswer.organization_id == user.organization_id,
        ScreeningAnswer.application_id == application.id,
        ScreeningAnswer.question_id == question.id,
    ))
    if answer:
        answer.answer = payload.answer
        answer.answered_by = user.id
    else:
        answer = ScreeningAnswer(organization_id=user.organization_id,
                                 application_id=application.id,
                                 question_id=question.id,
                                 answer=payload.answer,
                                 answered_by=user.id)
        db.add(answer)
    db.flush()
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id,
                    action="ats.screening_answer_recorded", entity_type="screening_answer",
                    entity_id=answer.id, after_data={"application_id": str(application.id)}))
    db.commit()
    return {"id": answer.id, "question_id": question.id, "answer": answer.answer}


@router.post("/applications/{application_id}/interviews", status_code=201)
def schedule_interview(
    application_id: uuid.UUID,
    payload: InterviewPayload,
    user: User = Depends(require_permission("applications.manage")),
    db: Session = Depends(get_db),
):
    application = _application(db, user.organization_id, application_id)
    if payload.scheduled_end <= payload.scheduled_start:
        raise HTTPException(status_code=422, detail="Interview end must be after its start")
    interviewer_ids = [str(interviewer_id) for interviewer_id in payload.interviewer_ids]
    interview = Interview(organization_id=user.organization_id,
                          application_id=application.id,
                          title=payload.title,
                          scheduled_start=payload.scheduled_start,
                          scheduled_end=payload.scheduled_end,
                          mode=payload.mode,
                          location_or_link=payload.location_or_link,
                          interviewer_ids=interviewer_ids,
                          agenda=payload.agenda,
                          status="scheduled",
                          created_by=user.id)
    db.add(interview)
    db.flush()
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id,
                    action="ats.interview_scheduled", entity_type="interview",
                    entity_id=interview.id,
                    after_data={"application_id": str(application.id),
                                "scheduled_start": payload.scheduled_start.isoformat()}))
    db.commit()
    db.refresh(interview)
    return {"id": interview.id, "title": interview.title,
            "scheduled_start": interview.scheduled_start,
            "scheduled_end": interview.scheduled_end, "status": interview.status}


@router.post("/interviews/{interview_id}/feedback", status_code=201)
def submit_interview_feedback(
    interview_id: uuid.UUID,
    payload: InterviewFeedbackPayload,
    user: User = Depends(require_permission("applications.manage")),
    db: Session = Depends(get_db),
):
    interview = db.scalar(select(Interview).where(Interview.id == interview_id,
                                                   Interview.organization_id == user.organization_id))
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    feedback = InterviewFeedback(organization_id=user.organization_id,
                                interview_id=interview.id,
                                reviewer_id=user.id,
                                rating=payload.rating,
                                recommendation=payload.recommendation,
                                feedback=payload.feedback)
    db.add(feedback)
    db.flush()
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id,
                    action="ats.interview_feedback_submitted", entity_type="interview_feedback",
                    entity_id=feedback.id,
                    after_data={"interview_id": str(interview.id),
                                "recommendation": payload.recommendation,
                                "rating": payload.rating}))
    db.commit()
    db.refresh(feedback)
    return {"id": feedback.id, "rating": feedback.rating,
            "recommendation": feedback.recommendation, "feedback": feedback.feedback}
