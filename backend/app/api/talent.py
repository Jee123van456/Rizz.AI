"""Tenant-scoped talent and recruitment API routes."""
# ruff: noqa: B008

import csv
import hashlib
import io
import uuid
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    Query,
    Response,
    UploadFile,
)
from fastapi.responses import FileResponse
from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.orm import Session

from app.api.auth import require_permission
from app.core.config import settings
from app.db.dependencies import get_db
from app.models import (
    Application,
    ApplicationStageHistory,
    AuditLog,
    Candidate,
    Department,
    ResumeDocument,
    User,
    Vacancy,
)
from app.models.security import DocumentProcessingJob
from app.schemas import (
    ApplicationCreate,
    CandidateCreate,
    CandidateUpdate,
    CandidateView,
    VacancyCreate,
)
from app.services.document_processing import private_storage_path, process_resume_job
from app.services.resume_parser import validate_resume_file

router = APIRouter(prefix="/api", tags=["talent and recruitment"])


@router.get("/candidates", response_model=list[CandidateView])
def list_candidates(
    q: str | None = Query(default=None, max_length=200),
    department_id: uuid.UUID | None = None,
    plant_id: uuid.UUID | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    user: User = Depends(require_permission("candidates.read")),
    db: Session = Depends(get_db),
):
    stmt = select(Candidate).where(Candidate.organization_id == user.organization_id)
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(or_(Candidate.full_name.ilike(pattern), Candidate.email.ilike(pattern), Candidate.current_company.ilike(pattern)))
    # Department and plant associations are currently vacancy/application scoped;
    # candidate-level filters will be enabled after an explicit profile assignment exists.
    if department_id or plant_id:
        raise HTTPException(status_code=422, detail="Candidate department and plant associations are not configured")
    return db.scalars(stmt.order_by(Candidate.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()


@router.post("/candidates", response_model=CandidateView, status_code=201)
def create_candidate(
    payload: CandidateCreate,
    user: User = Depends(require_permission("candidates.create")),
    db: Session = Depends(get_db),
):
    duplicate_match = []
    if payload.email:
        duplicate_match.append(func.lower(Candidate.email) == payload.email)
    if payload.phone:
        duplicate_match.append(Candidate.phone == payload.phone)
    if duplicate_match:
        existing = db.scalar(select(Candidate.id).where(
            Candidate.organization_id == user.organization_id,
            or_(*duplicate_match),
        ).limit(1))
        if existing:
            raise HTTPException(status_code=409, detail="A possible duplicate candidate already exists")
    candidate = Candidate(organization_id=user.organization_id, **payload.model_dump())
    db.add(candidate)
    db.flush()
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id, action="candidate.created", entity_type="candidate", entity_id=candidate.id))
    db.commit()
    db.refresh(candidate)
    return candidate


@router.get("/candidates/{candidate_id}", response_model=CandidateView)
def get_candidate(candidate_id: uuid.UUID, user: User = Depends(require_permission("candidates.read")), db: Session = Depends(get_db)):
    candidate = db.scalar(select(Candidate).where(Candidate.id == candidate_id, Candidate.organization_id == user.organization_id))
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return candidate


@router.patch("/candidates/{candidate_id}", response_model=CandidateView)
def update_candidate(candidate_id: uuid.UUID, payload: CandidateUpdate, user: User = Depends(require_permission("candidates.update")), db: Session = Depends(get_db)):
    candidate = db.scalar(select(Candidate).where(Candidate.id == candidate_id, Candidate.organization_id == user.organization_id))
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    changes = payload.model_dump(exclude_unset=True)
    if changes.get("email") or changes.get("phone"):
        conditions = []
        if changes.get("email"):
            conditions.append(func.lower(Candidate.email) == changes["email"])
        if changes.get("phone"):
            conditions.append(Candidate.phone == changes["phone"])
        duplicate = db.scalar(select(Candidate.id).where(
            Candidate.organization_id == user.organization_id,
            Candidate.id != candidate.id,
            or_(*conditions),
        ).limit(1))
        if duplicate:
            raise HTTPException(status_code=409, detail="A possible duplicate candidate already exists")
    changed_fields = sorted(changes)
    for key, value in changes.items():
        setattr(candidate, key, value)
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id, action="candidate.updated", entity_type="candidate", entity_id=candidate.id, after_data={"changed_fields": changed_fields}))
    db.commit()
    db.refresh(candidate)
    return candidate


@router.get("/candidates/{candidate_id}/resumes")
def list_candidate_resumes(candidate_id: uuid.UUID, user: User = Depends(require_permission("candidates.read")), db: Session = Depends(get_db)):
    candidate = db.scalar(select(Candidate.id).where(Candidate.id == candidate_id, Candidate.organization_id == user.organization_id))
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    resumes = db.scalars(select(ResumeDocument).where(
        ResumeDocument.organization_id == user.organization_id,
        ResumeDocument.candidate_id == candidate_id,
    ).order_by(ResumeDocument.version_number.desc())).all()
    return [{"id": resume.id, "original_filename": resume.original_filename, "mime_type": resume.mime_type,
             "file_size_bytes": resume.file_size_bytes, "version_number": resume.version_number,
             "processing_status": resume.processing_status, "uploaded_at": resume.uploaded_at} for resume in resumes]


@router.post("/candidates/{candidate_id}/resumes", status_code=202)
async def upload_candidate_resume(
    candidate_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    user: User = Depends(require_permission("resumes.upload")),
    db: Session = Depends(get_db),
):
    candidate = db.scalar(select(Candidate).where(Candidate.id == candidate_id, Candidate.organization_id == user.organization_id))
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    filename = Path(file.filename or "").name
    if not filename or len(filename) > 255:
        raise HTTPException(status_code=422, detail="A valid PDF or DOCX filename is required")
    content = await file.read(settings.MAX_RESUME_SIZE_MB * 1024 * 1024 + 1)
    if not content or len(content) > settings.MAX_RESUME_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"Resume size must be between 1 byte and {settings.MAX_RESUME_SIZE_MB} MB")
    try:
        mime_type = validate_resume_file(content, filename)
    except ValueError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc
    checksum = hashlib.sha256(content).hexdigest()
    db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:lock_key, 0))"),
        {"lock_key": f"resume-version:{user.organization_id}:{candidate_id}"},
    )
    duplicate = db.scalar(select(ResumeDocument.id).where(
        ResumeDocument.organization_id == user.organization_id,
        ResumeDocument.candidate_id == candidate_id,
        ResumeDocument.checksum_sha256 == checksum,
    ).limit(1))
    if duplicate:
        raise HTTPException(status_code=409, detail="This resume version is already on the candidate profile")
    version = (db.scalar(select(func.max(ResumeDocument.version_number)).where(
        ResumeDocument.organization_id == user.organization_id,
        ResumeDocument.candidate_id == candidate_id,
    )) or 0) + 1
    resume_id = uuid.uuid4()
    extension = ".pdf" if mime_type == "application/pdf" else ".docx"
    storage_key = f"{user.organization_id}/{candidate_id}/{resume_id}{extension}"
    path = private_storage_path(storage_key)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    current = path.parent
    root = Path(settings.PRIVATE_STORAGE_ROOT).resolve()
    while current != root and root in current.parents:
        current.chmod(0o700)
        current = current.parent
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    root.chmod(0o700)
    path.write_bytes(content)
    path.chmod(0o600)
    resume = ResumeDocument(
        id=resume_id,
        organization_id=user.organization_id,
        candidate_id=candidate_id,
        original_filename=filename,
        storage_key=storage_key,
        mime_type=mime_type,
        file_size_bytes=len(content),
        checksum_sha256=checksum,
        version_number=version,
        processing_status="queued",
        uploaded_by=user.id,
    )
    job = DocumentProcessingJob(
        organization_id=user.organization_id,
        resume_document_id=resume_id,
        status="queued",
    )
    db.add_all([resume, job])
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id, action="resume.uploaded", entity_type="resume_document", entity_id=resume_id, after_data={"file_size_bytes": len(content), "version_number": version}))
    try:
        db.commit()
    except Exception:
        db.rollback()
        path.unlink(missing_ok=True)
        raise
    background_tasks.add_task(process_resume_job, job.id)
    return {"id": resume.id, "candidate_id": candidate_id, "version_number": version, "processing_status": resume.processing_status, "processing_job_id": job.id}


@router.get("/resumes/{resume_id}/processing")
def get_resume_processing(resume_id: uuid.UUID, user: User = Depends(require_permission("candidates.read")), db: Session = Depends(get_db)):
    job = db.scalar(select(DocumentProcessingJob).where(
        DocumentProcessingJob.resume_document_id == resume_id,
        DocumentProcessingJob.organization_id == user.organization_id,
    ).order_by(DocumentProcessingJob.created_at.desc()))
    if not job:
        raise HTTPException(status_code=404, detail="Resume processing record not found")
    return {"id": job.id, "resume_document_id": job.resume_document_id, "status": job.status,
            "attempts": job.attempts, "extracted_data": job.extracted_data, "error_code": job.error_code,
            "created_at": job.created_at, "updated_at": job.updated_at}


@router.post("/resumes/{resume_id}/retry", status_code=202)
def retry_resume_processing(resume_id: uuid.UUID, background_tasks: BackgroundTasks, user: User = Depends(require_permission("resumes.upload")), db: Session = Depends(get_db)):
    job = db.scalar(select(DocumentProcessingJob).where(
        DocumentProcessingJob.resume_document_id == resume_id,
        DocumentProcessingJob.organization_id == user.organization_id,
    ).order_by(DocumentProcessingJob.created_at.desc()).with_for_update())
    if not job:
        raise HTTPException(status_code=404, detail="Resume processing record not found")
    if job.status != "failed" or job.attempts >= 3:
        raise HTTPException(status_code=409, detail="Only failed jobs with fewer than three attempts can be retried")
    job.status = "queued"
    job.error_code = None
    resume = db.scalar(select(ResumeDocument).where(ResumeDocument.id == resume_id, ResumeDocument.organization_id == user.organization_id))
    if resume:
        resume.processing_status = "queued"
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id, action="resume.parse_retried", entity_type="resume_document", entity_id=resume_id, after_data={"attempt": job.attempts + 1}))
    db.commit()
    background_tasks.add_task(process_resume_job, job.id)
    return {"id": job.id, "status": job.status}


def _resume_file_response(resume: ResumeDocument, inline: bool, db: Session, user: User):
    if inline and resume.mime_type != "application/pdf":
        raise HTTPException(status_code=415, detail="Inline preview is available for PDF files; download this DOCX document")
    path = private_storage_path(resume.storage_key)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Resume file not found")
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id, action="resume.previewed" if inline else "resume.downloaded", entity_type="resume_document", entity_id=resume.id))
    db.commit()
    safe_extension = ".pdf" if resume.mime_type == "application/pdf" else ".docx"
    return FileResponse(
        path,
        media_type=resume.mime_type,
        filename=f"resume-{resume.id}{safe_extension}",
        content_disposition_type="inline" if inline else "attachment",
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.get("/resumes/{resume_id}/preview")
def preview_resume(resume_id: uuid.UUID, user: User = Depends(require_permission("resumes.preview")), db: Session = Depends(get_db)):
    resume = db.scalar(select(ResumeDocument).where(ResumeDocument.id == resume_id, ResumeDocument.organization_id == user.organization_id))
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return _resume_file_response(resume, True, db, user)


@router.get("/resumes/{resume_id}/download")
def download_resume(resume_id: uuid.UUID, user: User = Depends(require_permission("resumes.download")), db: Session = Depends(get_db)):
    resume = db.scalar(select(ResumeDocument).where(ResumeDocument.id == resume_id, ResumeDocument.organization_id == user.organization_id))
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return _resume_file_response(resume, False, db, user)


@router.get("/departments")
def list_departments(user: User = Depends(require_permission("vacancies.read")), db: Session = Depends(get_db)):
    rows = db.scalars(select(Department).where(Department.organization_id == user.organization_id, Department.is_active.is_(True)).order_by(Department.name)).all()
    return [{"id": row.id, "name": row.name, "code": row.code} for row in rows]


@router.get("/vacancies")
def list_vacancies(
    status_filter: str | None = Query(default=None, alias="status", max_length=30),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    user: User = Depends(require_permission("vacancies.read")),
    db: Session = Depends(get_db),
):
    stmt = select(Vacancy).where(Vacancy.organization_id == user.organization_id)
    if status_filter:
        stmt = stmt.where(Vacancy.status == status_filter)
    rows = db.scalars(stmt.order_by(Vacancy.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return [{"id": row.id, "department_id": row.department_id, "title": row.title, "description": row.description,
             "experience_min_months": row.experience_min_months, "experience_max_months": row.experience_max_months,
             "status": row.status, "created_at": row.created_at} for row in rows]


@router.post("/vacancies", status_code=201)
def create_vacancy(payload: VacancyCreate, user: User = Depends(require_permission("vacancies.manage")), db: Session = Depends(get_db)):
    department = db.scalar(select(Department.id).where(Department.id == payload.department_id, Department.organization_id == user.organization_id))
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    if payload.experience_max_months is not None and payload.experience_max_months < payload.experience_min_months:
        raise HTTPException(status_code=422, detail="Maximum experience must be greater than or equal to minimum experience")
    vacancy = Vacancy(organization_id=user.organization_id, **payload.model_dump())
    db.add(vacancy)
    db.flush()
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id, action="vacancy.created", entity_type="vacancy", entity_id=vacancy.id))
    db.commit()
    db.refresh(vacancy)
    return {"id": vacancy.id, "department_id": vacancy.department_id, "title": vacancy.title, "description": vacancy.description,
            "experience_min_months": vacancy.experience_min_months, "experience_max_months": vacancy.experience_max_months,
            "status": vacancy.status, "created_at": vacancy.created_at}


@router.patch("/vacancies/{vacancy_id}/status")
def update_vacancy_status(
    vacancy_id: uuid.UUID,
    new_status: str = Query(pattern="^(draft|pending_approval|open|paused|closed|filled)$", alias="status"),
    user: User = Depends(require_permission("vacancies.approve")),
    db: Session = Depends(get_db),
):
    vacancy = db.scalar(select(Vacancy).where(Vacancy.id == vacancy_id, Vacancy.organization_id == user.organization_id))
    if not vacancy:
        raise HTTPException(status_code=404, detail="Vacancy not found")
    transitions = {
        "draft": {"pending_approval"},
        "pending_approval": {"draft", "open"},
        "open": {"paused", "closed", "filled"},
        "paused": {"open", "closed"},
        "closed": set(),
        "filled": set(),
    }
    if new_status not in transitions.get(vacancy.status, set()):
        raise HTTPException(status_code=409, detail=f"Cannot move vacancy from {vacancy.status} to {new_status}")
    previous = vacancy.status
    vacancy.status = new_status
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id, action="vacancy.status_changed", entity_type="vacancy", entity_id=vacancy.id, before_data={"status": previous}, after_data={"status": new_status}))
    db.commit()
    return {"id": vacancy.id, "status": vacancy.status}


@router.post("/applications", status_code=201)
def create_application(payload: ApplicationCreate, user: User = Depends(require_permission("applications.manage")), db: Session = Depends(get_db)):
    candidate = db.scalar(select(Candidate.id).where(Candidate.id == payload.candidate_id, Candidate.organization_id == user.organization_id))
    vacancy = db.scalar(select(Vacancy).where(Vacancy.id == payload.vacancy_id, Vacancy.organization_id == user.organization_id))
    if not candidate or not vacancy:
        raise HTTPException(status_code=404, detail="Candidate or vacancy not found")
    if vacancy.status != "open":
        raise HTTPException(status_code=409, detail="Applications can only be added to open vacancies")
    existing = db.scalar(select(Application.id).where(
        Application.organization_id == user.organization_id,
        Application.candidate_id == payload.candidate_id,
        Application.vacancy_id == payload.vacancy_id,
    ))
    if existing:
        raise HTTPException(status_code=409, detail="Candidate already has an application for this vacancy")
    application = Application(organization_id=user.organization_id, candidate_id=payload.candidate_id, vacancy_id=payload.vacancy_id, status="applied")
    db.add(application)
    db.flush()
    db.add(ApplicationStageHistory(
        organization_id=user.organization_id,
        application_id=application.id,
        from_status=None,
        to_status="applied",
        changed_by=user.id,
    ))
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id, action="application.created", entity_type="application", entity_id=application.id))
    db.commit()
    return {"id": application.id, "candidate_id": application.candidate_id, "vacancy_id": application.vacancy_id, "status": application.status, "applied_at": application.applied_at}


@router.get("/applications")
def list_applications(
    status_filter: str | None = Query(default=None, alias="status", max_length=40),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    user: User = Depends(require_permission("applications.manage")),
    db: Session = Depends(get_db),
):
    stmt = select(Application, Candidate.full_name, Vacancy.title).join(
        Candidate, and_(Candidate.id == Application.candidate_id, Candidate.organization_id == Application.organization_id)
    ).join(Vacancy, and_(Vacancy.id == Application.vacancy_id, Vacancy.organization_id == Application.organization_id)).where(
        Application.organization_id == user.organization_id
    )
    if status_filter:
        stmt = stmt.where(Application.status == status_filter)
    rows = db.execute(stmt.order_by(Application.applied_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return [{"id": app.id, "candidate_id": app.candidate_id, "candidate_name": name, "vacancy_id": app.vacancy_id,
             "vacancy_title": title, "status": app.status, "applied_at": app.applied_at} for app, name, title in rows]


@router.patch("/applications/{application_id}/status")
def update_application_status(
    application_id: uuid.UUID,
    new_status: str = Query(pattern="^(applied|sourcing|screening|under_review|shortlisted|shared_with_department|interview|on_hold|offered|hired|rejected|withdrawn)$", alias="status"),
    reason: str | None = Query(default=None, max_length=2000),
    user: User = Depends(require_permission("applications.manage")),
    db: Session = Depends(get_db),
):
    application = db.scalar(select(Application).where(Application.id == application_id, Application.organization_id == user.organization_id))
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    previous = application.status
    transitions = {
        "applied": {"sourcing", "screening", "under_review", "withdrawn", "rejected"},
        "sourcing": {"screening", "under_review", "shortlisted", "on_hold", "withdrawn", "rejected"},
        "screening": {"under_review", "shortlisted", "on_hold", "withdrawn", "rejected"},
        "under_review": {"shortlisted", "shared_with_department", "on_hold", "withdrawn", "rejected"},
        "shortlisted": {"shared_with_department", "interview", "on_hold", "withdrawn", "rejected"},
        "shared_with_department": {"interview", "on_hold", "withdrawn", "rejected"},
        "interview": {"offered", "on_hold", "withdrawn", "rejected"},
        "on_hold": {"sourcing", "screening", "under_review", "shortlisted", "interview", "withdrawn", "rejected"},
        "offered": {"hired", "withdrawn", "rejected"},
        "hired": set(),
        "rejected": set(),
        "withdrawn": set(),
    }
    if new_status not in transitions.get(previous, set()):
        raise HTTPException(status_code=409, detail=f"Cannot move application from {previous} to {new_status}")
    application.status = new_status
    db.add(ApplicationStageHistory(
        organization_id=user.organization_id,
        application_id=application.id,
        from_status=previous,
        to_status=new_status,
        reason=reason,
        changed_by=user.id,
    ))
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id, action="application.status_changed", entity_type="application", entity_id=application.id, before_data={"status": previous}, after_data={"status": new_status}))
    db.commit()
    return {"id": application.id, "status": application.status}


@router.get("/dashboard")
def dashboard(
    date_from: date | None = None,
    date_to: date | None = None,
    department_id: uuid.UUID | None = None,
    user: User = Depends(require_permission("analytics.view")),
    db: Session = Depends(get_db),
):
    if date_from and date_to and date_to < date_from:
        raise HTTPException(status_code=422, detail="date_to must be on or after date_from")
    start = datetime.combine(date_from, time.min, tzinfo=UTC) if date_from else None
    end = datetime.combine(date_to + timedelta(days=1), time.min, tzinfo=UTC) if date_to else None
    candidate_query = select(func.count(func.distinct(Candidate.id))).where(Candidate.organization_id == user.organization_id)
    vacancy_query = select(func.count(Vacancy.id)).where(Vacancy.organization_id == user.organization_id)
    application_query = select(func.count(Application.id)).where(Application.organization_id == user.organization_id)
    if start:
        candidate_query = candidate_query.where(Candidate.created_at >= start)
        vacancy_query = vacancy_query.where(Vacancy.created_at >= start)
        application_query = application_query.where(Application.applied_at >= start)
    if end:
        candidate_query = candidate_query.where(Candidate.created_at < end)
        vacancy_query = vacancy_query.where(Vacancy.created_at < end)
        application_query = application_query.where(Application.applied_at < end)
    if department_id:
        vacancy_query = vacancy_query.where(Vacancy.department_id == department_id)
        application_query = application_query.join(Vacancy, and_(Vacancy.id == Application.vacancy_id, Vacancy.organization_id == Application.organization_id)).where(Vacancy.department_id == department_id)
        candidate_query = candidate_query.join(Application, and_(Application.candidate_id == Candidate.id, Application.organization_id == Candidate.organization_id)).join(Vacancy, and_(Vacancy.id == Application.vacancy_id, Vacancy.organization_id == Application.organization_id)).where(Vacancy.department_id == department_id)
    counts_query = select(Application.status, func.count(Application.id)).where(
        Application.organization_id == user.organization_id,
        *([Application.applied_at >= start] if start else []),
        *([Application.applied_at < end] if end else []),
    )
    if department_id:
        counts_query = counts_query.join(Vacancy, and_(Vacancy.id == Application.vacancy_id, Vacancy.organization_id == Application.organization_id)).where(Vacancy.department_id == department_id)
    counts = db.execute(counts_query.group_by(Application.status)).all()
    return {
        "definitions": {
            "total_candidates": "Candidate profiles created in the selected period; department filter limits to applicants for vacancies in that department.",
            "active_vacancies": "Vacancies currently in open status.",
            "total_applications": "Applications submitted in the selected period.",
            "shortlisted": "Applications with status shortlisted.",
            "hired": "Applications with status hired.",
        },
        "total_candidates": db.scalar(candidate_query) or 0,
        "active_vacancies": db.scalar(select(func.count(Vacancy.id)).where(Vacancy.organization_id == user.organization_id, Vacancy.status == "open", *([Vacancy.department_id == department_id] if department_id else []))) or 0,
        "total_applications": db.scalar(application_query) or 0,
        "pipeline": {row[0]: row[1] for row in counts},
        "shortlisted": next((count for name, count in counts if name == "shortlisted"), 0),
        "hired": next((count for name, count in counts if name == "hired"), 0),
    }


@router.get("/analytics/applications.csv")
def export_applications_csv(user: User = Depends(require_permission("analytics.view")), db: Session = Depends(get_db)):
    rows = db.execute(select(Application, Candidate.full_name, Vacancy.title).join(
        Candidate, and_(Candidate.id == Application.candidate_id, Candidate.organization_id == Application.organization_id)
    ).join(Vacancy, and_(Vacancy.id == Application.vacancy_id, Vacancy.organization_id == Application.organization_id)).where(
        Application.organization_id == user.organization_id
    ).order_by(Application.applied_at.desc())).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["application_id", "candidate", "vacancy", "status", "applied_at"])
    for application, candidate_name, vacancy_title in rows:
        writer.writerow([application.id, candidate_name, vacancy_title, application.status, application.applied_at.isoformat()])
    return Response(content=output.getvalue(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=applications.csv"})
