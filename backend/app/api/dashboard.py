"""Command Center dashboard layout persistence."""
# ruff: noqa: B008

import uuid
from datetime import UTC, date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.api.auth import require_permission
from app.db.dependencies import get_db
from app.models import (
    Application,
    AuditLog,
    DashboardView,
    Department,
    Role,
    RolePermission,
    User,
    UserRole,
    Vacancy,
    Candidate,
    CandidateNote,
    Plant,
    Skill,
    RecruitmentRequirement,
    DepartmentCandidateShortlist,
    RecruiterTask,
    Interview,
    ApplicationAssignment,
    ScreeningQuestion,
    ScreeningAnswer,
    RecruitmentPipeline,
    PipelineStage,
    AiConversation,
    AiMessage,
    AiToolExecution,
    ResumeDocument,
    DocumentProcessingJob,
)
from sqlalchemy import inspect as sqlalchemy_inspect
from pydantic import BaseModel

router = APIRouter(prefix="/api/dashboard", tags=["command center"])
ALLOWED_WIDGETS = {"kpis", "pipeline", "outcomes", "department_hiring", "vacancy_ageing", "activity"}


class DashboardViewInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    widgets: list[str] = Field(min_length=1, max_length=12)
    filters: dict[str, str] = Field(default_factory=dict)
    is_shared: bool = False

    @classmethod
    def validate_widgets(cls, values: list[str]) -> list[str]:
        if len(values) != len(set(values)) or not set(values) <= ALLOWED_WIDGETS:
            raise ValueError("widgets must be unique supported Command Center widget identifiers")
        return values

    from pydantic import field_validator

    _validate_widgets = field_validator("widgets")(validate_widgets)


def _can_manage_shared(db: Session, user: User) -> bool:
    return bool(db.scalar(
        select(RolePermission.permission_name)
        .join(Role, (Role.id == RolePermission.role_id) & (Role.organization_id == RolePermission.organization_id))
        .join(UserRole, (UserRole.role_id == Role.id) & (UserRole.organization_id == Role.organization_id))
        .where(UserRole.user_id == user.id, UserRole.organization_id == user.organization_id,
               RolePermission.permission_name == "users.manage").limit(1)
    ))


def _view_json(view: DashboardView) -> dict:
    return {"id": view.id, "name": view.name, "widgets": view.widgets,
            "filters": view.filters, "is_shared": view.is_shared,
            "owner_user_id": view.owner_user_id, "updated_at": view.updated_at}


@router.get("/intelligence")
def dashboard_intelligence(
    department_id: uuid.UUID | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    user: User = Depends(require_permission("analytics.view")),
    db: Session = Depends(get_db),
):
    """Return current organization-scoped operating detail for Command Center widgets."""
    if date_from and date_to and date_to < date_from:
        raise HTTPException(status_code=422, detail="date_to must be on or after date_from")
    start = datetime.combine(date_from, time.min, tzinfo=UTC) if date_from else None
    end = datetime.combine(date_to + timedelta(days=1), time.min, tzinfo=UTC) if date_to else None
    vacancy_period = ([Vacancy.created_at >= start] if start else []) + ([Vacancy.created_at < end] if end else [])
    departments = db.execute(
        select(Department.id, Department.name, func.count(Vacancy.id))
        .outerjoin(Vacancy, and_(Vacancy.department_id == Department.id,
                                 Vacancy.organization_id == Department.organization_id,
                                 Vacancy.status == "open", *vacancy_period))
        .where(Department.organization_id == user.organization_id, Department.is_active.is_(True),
               *([Department.id == department_id] if department_id else []))
        .group_by(Department.id, Department.name).order_by(func.count(Vacancy.id).desc(), Department.name)
    ).all()
    ageing_rows = db.execute(
        select(Vacancy.id, Vacancy.title, Department.name, Vacancy.created_at,
               func.count(Application.id).label("applications"))
        .join(Department, and_(Department.id == Vacancy.department_id,
                               Department.organization_id == Vacancy.organization_id))
        .outerjoin(Application, and_(Application.vacancy_id == Vacancy.id,
                                     Application.organization_id == Vacancy.organization_id))
        .where(Vacancy.organization_id == user.organization_id, Vacancy.status == "open",
               *vacancy_period, *([Vacancy.department_id == department_id] if department_id else []))
        .group_by(Vacancy.id, Vacancy.title, Department.name, Vacancy.created_at)
        .order_by(Vacancy.created_at.asc()).limit(20)
    ).all()
    activity = db.execute(
        select(AuditLog.id, AuditLog.action, AuditLog.entity_type, AuditLog.created_at)
        .where(AuditLog.organization_id == user.organization_id,
               *([AuditLog.created_at >= start] if start else []),
               *([AuditLog.created_at < end] if end else []))
        .order_by(AuditLog.created_at.desc()).limit(10)
    ).all()
    now = datetime.now(UTC)
    return {
        "data_as_of": now,
        "department_hiring": [{"department_id": row[0], "department": row[1], "open_vacancies": row[2]} for row in departments],
        "vacancy_ageing": [{"vacancy_id": row[0], "title": row[1], "department": row[2],
                            "created_at": row[3], "age_days": max(0, (now - row[3]).days),
                            "application_count": row[4]} for row in ageing_rows],
        "recent_activity": [{"id": row[0], "action": row[1], "entity_type": row[2], "created_at": row[3]} for row in activity],
        "definitions": {"department_hiring": "Count of vacancies currently in open status by department.",
                        "vacancy_ageing": "Open vacancies ordered by creation date; age is elapsed calendar days since created_at.",
                        "recent_activity": "Latest organization audit events; actor and personal data are omitted."},
    }


@router.get("/views")
def list_dashboard_views(user: User = Depends(require_permission("analytics.view")), db: Session = Depends(get_db)):
    views = db.scalars(select(DashboardView).where(
        DashboardView.organization_id == user.organization_id,
        (DashboardView.owner_user_id == user.id) | DashboardView.is_shared.is_(True),
    ).order_by(DashboardView.is_shared.desc(), DashboardView.name)).all()
    return [_view_json(view) for view in views]


@router.post("/views", status_code=201)
def save_dashboard_view(payload: DashboardViewInput, user: User = Depends(require_permission("analytics.view")), db: Session = Depends(get_db)):
    if payload.is_shared and not _can_manage_shared(db, user):
        raise HTTPException(status_code=403, detail="Managing shared dashboards requires users.manage")
    view = DashboardView(organization_id=user.organization_id, owner_user_id=user.id,
                         name=payload.name.strip(), widgets=payload.widgets,
                         filters=payload.filters, is_shared=payload.is_shared)
    db.add(view)
    db.flush()
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id, action="dashboard_view.created",
                    entity_type="dashboard_view", entity_id=view.id,
                    after_data={"name": view.name, "is_shared": view.is_shared}))
    db.commit()
    db.refresh(view)
    return _view_json(view)


@router.put("/views/{view_id}")
def update_dashboard_view(view_id: uuid.UUID, payload: DashboardViewInput, user: User = Depends(require_permission("analytics.view")), db: Session = Depends(get_db)):
    view = db.scalar(select(DashboardView).where(DashboardView.id == view_id,
        DashboardView.organization_id == user.organization_id))
    if not view or (view.owner_user_id != user.id and not _can_manage_shared(db, user)):
        raise HTTPException(status_code=404, detail="Dashboard view not found")
    if payload.is_shared and not _can_manage_shared(db, user):
        raise HTTPException(status_code=403, detail="Managing shared dashboards requires users.manage")
    view.name, view.widgets, view.filters, view.is_shared = payload.name.strip(), payload.widgets, payload.filters, payload.is_shared
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id, action="dashboard_view.updated",
                    entity_type="dashboard_view", entity_id=view.id,
                    after_data={"name": view.name, "is_shared": view.is_shared}))
    db.commit()
    db.refresh(view)
    return _view_json(view)


@router.delete("/views/{view_id}", status_code=204)
def delete_dashboard_view(view_id: uuid.UUID, user: User = Depends(require_permission("analytics.view")), db: Session = Depends(get_db)):
    view = db.scalar(select(DashboardView).where(DashboardView.id == view_id,
        DashboardView.organization_id == user.organization_id))
    if not view or (view.owner_user_id != user.id and not _can_manage_shared(db, user)):
        raise HTTPException(status_code=404, detail="Dashboard view not found")
    if view.is_shared and not _can_manage_shared(db, user):
        raise HTTPException(status_code=403, detail="Managing shared dashboards requires users.manage")
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id, action="dashboard_view.deleted",
                    entity_type="dashboard_view", entity_id=view.id))
    db.delete(view)
    db.commit()


class CrudPayload(BaseModel):
    values: dict[str, object] = Field(default_factory=dict)


class AgentRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: uuid.UUID | None = None
    confirmed_write: bool = False


CRUD_ENTITIES = {
    "departments": (Department, "vacancies.read", "vacancies.manage", "vacancies.manage"),
    "plants": (Plant, "vacancies.read", "vacancies.manage", "vacancies.manage"),
    "skills": (Skill, "candidates.read", "candidates.update", "candidates.update"),
    "candidates": (Candidate, "candidates.read", "candidates.create", "candidates.update"),
    "vacancies": (Vacancy, "vacancies.read", "vacancies.manage", "vacancies.manage"),
    "applications": (Application, "applications.manage", "applications.manage", "applications.manage"),
    "candidate_notes": (CandidateNote, "candidates.read", "candidates.update", "candidates.update"),
    "pipelines": (RecruitmentPipeline, "applications.manage", "applications.manage", "applications.manage"),
    "pipeline_stages": (PipelineStage, "applications.manage", "applications.manage", "applications.manage"),
    "tasks": (RecruiterTask, "applications.manage", "applications.manage", "applications.manage"),
    "interviews": (Interview, "applications.manage", "applications.manage", "applications.manage"),
    "screening_questions": (ScreeningQuestion, "applications.manage", "vacancies.manage", "vacancies.manage"),
    "screening_answers": (ScreeningAnswer, "applications.manage", "applications.manage", "applications.manage"),
    "requirements": (RecruitmentRequirement, "vacancies.read", "vacancies.manage", "vacancies.manage"),
    "shortlists": (DepartmentCandidateShortlist, "vacancies.read", "vacancies.manage", "vacancies.manage"),
}

PROTECTED_COLUMNS = {"id", "organization_id", "created_at", "updated_at", "password_hash",
                     "refresh_token_hash", "storage_key", "checksum_sha256"}


def _has_permission(db: Session, user: User, permission: str) -> bool:
    return bool(db.scalar(
        select(RolePermission.permission_name)
        .join(Role, and_(Role.id == RolePermission.role_id,
                         Role.organization_id == RolePermission.organization_id))
        .join(UserRole, and_(UserRole.role_id == Role.id,
                             UserRole.organization_id == Role.organization_id))
        .where(UserRole.organization_id == user.organization_id,
               UserRole.user_id == user.id,
               RolePermission.permission_name == permission)
        .limit(1)
    ))


def _serialize_crud_row(row):
    result = {}
    for column in sqlalchemy_inspect(row).mapper.columns:
        if column.key in PROTECTED_COLUMNS:
            continue
        value = getattr(row, column.key)
        if isinstance(value, uuid.UUID):
            value = str(value)
        elif isinstance(value, datetime):
            value = value.isoformat()
        result[column.key] = value
    result["id"] = str(row.id)
    return result


def _coerce_crud_value(db_column, value):
    if value is None:
        return None
    type_name = str(db_column.type)
    if "UUID" in type_name:
        return uuid.UUID(str(value))
    if "INTEGER" in type_name:
        return int(value)
    if "NUMERIC" in type_name or "FLOAT" in type_name:
        return float(value)
    if "BOOLEAN" in type_name:
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in {"true", "1", "yes", "on"}
    if "JSON" in type_name:
        return value if isinstance(value, (dict, list)) else str(value)
    if "DATETIME" in type_name:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return parsed
    return str(value)


@router.get("/admin/entities")
def dashboard_crud_entities(user: User = Depends(require_permission("analytics.view")), db: Session = Depends(get_db)):
    entities = []
    for name, (_, read_permission, create_permission, update_permission) in CRUD_ENTITIES.items():
        if _has_permission(db, user, read_permission):
            entities.append({
                "name": name,
                "can_create": _has_permission(db, user, create_permission),
                "can_update": _has_permission(db, user, update_permission),
                "can_delete": _has_permission(db, user, update_permission),
            })
    return entities


@router.get("/admin/entities/{entity}")
def dashboard_crud_list(entity: str, page: int = Query(default=1, ge=1),
                        page_size: int = Query(default=25, ge=1, le=100),
                        user: User = Depends(require_permission("analytics.view")),
                        db: Session = Depends(get_db)):
    config = CRUD_ENTITIES.get(entity)
    if not config:
        raise HTTPException(status_code=404, detail="Dashboard entity not found")
    model, read_permission, _, _ = config
    if not _has_permission(db, user, read_permission):
        raise HTTPException(status_code=403, detail="Permission denied")
    mapper = sqlalchemy_inspect(model)
    columns = {column.key for column in mapper.columns}
    order_column = model.updated_at if "updated_at" in columns else (
        model.created_at if "created_at" in columns else model.id
    )
    rows = db.scalars(select(model).where(model.organization_id == user.organization_id)
                      .order_by(order_column.desc())
                      .offset((page - 1) * page_size).limit(page_size)).all()
    return [_serialize_crud_row(row) for row in rows]


@router.post("/admin/entities/{entity}", status_code=201)
def dashboard_crud_create(entity: str, payload: CrudPayload,
                          user: User = Depends(require_permission("analytics.view")),
                          db: Session = Depends(get_db)):
    config = CRUD_ENTITIES.get(entity)
    if not config:
        raise HTTPException(status_code=404, detail="Dashboard entity not found")
    model, _, create_permission, _ = config
    if not _has_permission(db, user, create_permission):
        raise HTTPException(status_code=403, detail="Permission denied")
    mapper = sqlalchemy_inspect(model)
    allowed = {column.key: column for column in mapper.columns
               if column.key not in PROTECTED_COLUMNS}
    unknown = set(payload.values) - set(allowed)
    if unknown:
        raise HTTPException(status_code=422, detail=f"Unsupported fields: {', '.join(sorted(unknown))}")
    values = {"organization_id": user.organization_id}
    for key, value in payload.values.items():
        values[key] = _coerce_crud_value(allowed[key], value)
    row = model(**values)
    db.add(row)
    db.flush()
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id,
                    action="dashboard_crud.created", entity_type=entity, entity_id=row.id,
                    after_data={"fields": sorted(payload.values)}))
    db.commit()
    db.refresh(row)
    return _serialize_crud_row(row)


@router.patch("/admin/entities/{entity}/{row_id}")
def dashboard_crud_update(entity: str, row_id: uuid.UUID, payload: CrudPayload,
                          user: User = Depends(require_permission("analytics.view")),
                          db: Session = Depends(get_db)):
    config = CRUD_ENTITIES.get(entity)
    if not config:
        raise HTTPException(status_code=404, detail="Dashboard entity not found")
    model, _, _, update_permission = config
    if not _has_permission(db, user, update_permission):
        raise HTTPException(status_code=403, detail="Permission denied")
    row = db.scalar(select(model).where(model.id == row_id,
                                        model.organization_id == user.organization_id))
    if not row:
        raise HTTPException(status_code=404, detail="Dashboard record not found")
    mapper = sqlalchemy_inspect(model)
    allowed = {column.key: column for column in mapper.columns
               if column.key not in PROTECTED_COLUMNS}
    unknown = set(payload.values) - set(allowed)
    if unknown:
        raise HTTPException(status_code=422, detail=f"Unsupported fields: {', '.join(sorted(unknown))}")
    before = {key: getattr(row, key) for key in payload.values}
    for key, value in payload.values.items():
        setattr(row, key, _coerce_crud_value(allowed[key], value))
    db.flush()
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id,
                    action="dashboard_crud.updated", entity_type=entity, entity_id=row.id,
                    before_data={key: str(value) if isinstance(value, (uuid.UUID, datetime)) else value
                                 for key, value in before.items()},
                    after_data={"fields": sorted(payload.values)}))
    db.commit()
    db.refresh(row)
    return _serialize_crud_row(row)


@router.delete("/admin/entities/{entity}/{row_id}", status_code=204)
def dashboard_crud_delete(entity: str, row_id: uuid.UUID,
                          user: User = Depends(require_permission("analytics.view")),
                          db: Session = Depends(get_db)):
    config = CRUD_ENTITIES.get(entity)
    if not config:
        raise HTTPException(status_code=404, detail="Dashboard entity not found")
    model, _, _, update_permission = config
    if not _has_permission(db, user, update_permission):
        raise HTTPException(status_code=403, detail="Permission denied")
    row = db.scalar(select(model).where(model.id == row_id,
                                        model.organization_id == user.organization_id))
    if not row:
        raise HTTPException(status_code=404, detail="Dashboard record not found")
    db.delete(row)
    db.flush()
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id,
                    action="dashboard_crud.deleted", entity_type=entity, entity_id=row.id))
    db.commit()


def _extract_candidate_terms(message: str) -> tuple[str | None, int | None]:
    words = message.lower()
    q = None
    for known in ("mechanical maintenance", "rolling mill", "hydraulic", "hydraulics",
                  "PLC", "automation", "annealing", "pickling", "heat treatment",
                  "breakdown maintenance", "preventive maintenance", "gearbox", "pumps"):
        if known.lower() in words:
            q = known
            break
    experience = None
    import re
    match = re.search(r"(?:five|5|\b\d+\b)\s*(?:years?|yrs?)", words)
    if match:
        token = match.group(0).split()[0]
        experience = 60 if token in {"five", "5"} else int(token) * 12
    return q, experience


@router.get("/agents/conversations")
def list_agent_conversations(user: User = Depends(require_permission("candidates.read")),
                             db: Session = Depends(get_db)):
    conversations = db.scalars(select(AiConversation).where(
        AiConversation.organization_id == user.organization_id,
        AiConversation.owner_user_id == user.id,
    ).order_by(AiConversation.updated_at.desc()).limit(25)).all()
    return [{"id": row.id, "title": row.title, "updated_at": row.updated_at}
            for row in conversations]


@router.get("/agents/conversations/{conversation_id}/messages")
def list_agent_messages(conversation_id: uuid.UUID,
                        user: User = Depends(require_permission("candidates.read")),
                        db: Session = Depends(get_db)):
    conversation = db.scalar(select(AiConversation).where(
        AiConversation.id == conversation_id,
        AiConversation.organization_id == user.organization_id,
        AiConversation.owner_user_id == user.id,
    ))
    if not conversation:
        raise HTTPException(status_code=404, detail="Agent conversation not found")
    messages = db.scalars(select(AiMessage).where(
        AiMessage.organization_id == user.organization_id,
        AiMessage.conversation_id == conversation.id,
    ).order_by(AiMessage.created_at)).all()
    return [{"id": row.id, "role": row.role, "content": row.content,
             "structured_data": row.structured_data, "created_at": row.created_at}
            for row in messages]


@router.post("/agents/run")
def run_agent(payload: AgentRequest,
              user: User = Depends(require_permission("candidates.read")),
              db: Session = Depends(get_db)):
    conversation = None
    if payload.conversation_id:
        conversation = db.scalar(select(AiConversation).where(
            AiConversation.id == payload.conversation_id,
            AiConversation.organization_id == user.organization_id,
            AiConversation.owner_user_id == user.id,
        ))
        if not conversation:
            raise HTTPException(status_code=404, detail="Agent conversation not found")
    if not conversation:
        conversation = AiConversation(organization_id=user.organization_id,
                                      owner_user_id=user.id,
                                      title="Rizz Agent Conversation")
        db.add(conversation)
        db.flush()

    db.add(AiMessage(organization_id=user.organization_id,
                     conversation_id=conversation.id,
                     user_id=user.id,
                     role="user",
                     content=payload.message))
    message = payload.message.lower()

    if any(write_word in message for write_word in ("create task", "create a task", "add task", "schedule interview",
                                                     "move candidate", "add to shortlist")):
        if not payload.confirmed_write:
            result = {
                "agent": "Rizz Copilot",
                "intent": "write_action_confirmation",
                "confirmation_required": True,
                "summary": "This request could modify recruitment records.",
                "candidates": [],
                "evidence": [],
                "follow_up": ["Confirm the exact action to continue."],
            }
            tool_status = "confirmation_required"
            tool_name = "write_operation_guard"
        else:
            result = {
                "agent": "Rizz Copilot",
                "intent": "write_action",
                "confirmation_required": False,
                "summary": "Write confirmation was received, but no single target was supplied. No record was changed.",
                "candidates": [],
                "evidence": [],
                "follow_up": ["Open the Applications or Industrial Talent page and perform the specific operation."],
            }
            tool_status = "blocked_missing_target"
            tool_name = "write_operation_guard"
    elif "open requirement" in message or "requirements" in message or "department" in message:
        requirements = db.scalars(select(RecruitmentRequirement).where(
            RecruitmentRequirement.organization_id == user.organization_id,
            RecruitmentRequirement.status == "active",
        ).order_by(RecruitmentRequirement.updated_at.desc()).limit(25)).all()
        result = {
            "agent": "Rizz Scout",
            "intent": "open_requirements",
            "confirmation_required": False,
            "summary": f"Found {len(requirements)} active requirements.",
            "requirements": [{"id": str(row.id), "title": row.title,
                              "department_id": str(row.department_id),
                              "minimum_experience_months": row.experience_min_months}
                             for row in requirements],
            "candidates": [],
            "evidence": [],
            "follow_up": ["Choose a requirement to evaluate existing candidates."],
        }
        tool_status = "completed"
        tool_name = "get_department_requirements"
    else:
        term, minimum_months = _extract_candidate_terms(payload.message)
        stmt = select(Candidate).where(Candidate.organization_id == user.organization_id)
        if term:
            pattern = f"%{term}%"
            stmt = stmt.where(or_(Candidate.full_name.ilike(pattern),
                                  Candidate.current_company.ilike(pattern),
                                  Candidate.highest_qualification.ilike(pattern)))
        if minimum_months:
            stmt = stmt.where(or_(Candidate.total_experience_months >= minimum_months,
                                  Candidate.total_experience_months.is_(None)))
        candidates = db.scalars(stmt.order_by(Candidate.updated_at.desc()).limit(25)).all()
        candidate_rows = []
        evidence_rows = []
        for candidate in candidates:
            resume = db.scalar(select(ResumeDocument).where(
                ResumeDocument.organization_id == user.organization_id,
                ResumeDocument.candidate_id == candidate.id,
            ).order_by(ResumeDocument.version_number.desc()).limit(1))
            resume_evidence = None
            if resume:
                job = db.scalar(select(DocumentProcessingJob).where(
                    DocumentProcessingJob.organization_id == user.organization_id,
                    DocumentProcessingJob.resume_document_id == resume.id,
                ).order_by(DocumentProcessingJob.created_at.desc()).limit(1))
                resume_evidence = {
                    "resume_id": str(resume.id),
                    "filename": resume.original_filename,
                    "processing_status": resume.processing_status,
                    "extracted": job.extracted_data if job else None,
                }
                evidence_rows.append(resume_evidence)
            candidate_rows.append({
                "id": str(candidate.id),
                "full_name": candidate.full_name,
                "email": candidate.email,
                "current_company": candidate.current_company,
                "total_experience_months": candidate.total_experience_months,
                "highest_qualification": candidate.highest_qualification,
                "resume_evidence": resume_evidence,
            })
        result = {
            "agent": "Rizz Scout",
            "intent": "candidate_search",
            "confirmation_required": False,
            "search_term": term,
            "minimum_experience_months": minimum_months,
            "summary": f"Found {len(candidate_rows)} organization-scoped candidate records.",
            "candidates": candidate_rows,
            "evidence": evidence_rows,
            "follow_up": ["Narrow by department or open requirement.",
                          "Request a fit evaluation before shortlist decisions."],
        }
        tool_status = "completed"
        tool_name = "search_candidates"

    db.add(AiToolExecution(
        organization_id=user.organization_id,
        conversation_id=conversation.id,
        user_id=user.id,
        tool_name=tool_name,
        input_data={"message": payload.message, "confirmed_write": payload.confirmed_write},
        output_summary={"status": tool_status, "intent": result["intent"],
                        "candidate_count": len(result.get("candidates", []))},
        status=tool_status,
        confirmation_required=result["confirmation_required"],
    ))
    db.add(AiMessage(organization_id=user.organization_id,
                     conversation_id=conversation.id,
                     user_id=user.id,
                     role="assistant",
                     content=result["summary"],
                     structured_data=result))
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id,
                    action="ai.agent_executed", entity_type="ai_conversation",
                    entity_id=conversation.id,
                    after_data={"tool": tool_name, "status": tool_status}))
    db.commit()
    return {"conversation_id": str(conversation.id), **result}
