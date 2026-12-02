"""Industrial talent discovery, matching and department shortlisting APIs."""
# ruff: noqa: B008

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.api.auth import require_permission
from app.db.dependencies import get_db
from app.models import (
    AuditLog,
    Candidate,
    Department,
    DepartmentManagerAssignment,
    DepartmentCandidateShortlist,
    CandidateRequirementEvaluation,
    DepartmentManagerReview,
    DocumentProcessingJob,
    RecruitmentRequirement,
    RequirementVersion,
    ResumeDocument,
    Role,
    ShortlistStageHistory,
    User,
    UserRole,
)

router = APIRouter(prefix="/api/industrial", tags=["industrial talent"])


class RequirementPayload(BaseModel):
    department_id: uuid.UUID
    plant_id: uuid.UUID | None = None
    title: str = Field(min_length=1, max_length=200)
    job_role: str | None = Field(default=None, max_length=200)
    number_of_positions: int = Field(default=1, ge=1, le=1000)
    experience_min_months: int = Field(default=0, ge=0, le=960)
    experience_max_months: int | None = Field(default=None, ge=0, le=960)
    status: str = Field(default="draft", pattern="^(draft|active|paused|closed)$")
    required_qualification: str | None = None
    preferred_qualification: str | None = None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    industrial_experience: list[str] = Field(default_factory=list)
    manufacturing_experience: list[str] = Field(default_factory=list)
    equipment_exposure: list[str] = Field(default_factory=list)
    process_knowledge: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    responsibilities: str | None = None
    mandatory_requirements: list[str] = Field(default_factory=list)
    preferred_requirements: list[str] = Field(default_factory=list)
    additional_notes: str | None = None


class ShortlistPayload(BaseModel):
    candidate_id: uuid.UUID
    reason: str | None = None


class StagePayload(BaseModel):
    stage: str
    reason: str | None = None


class ReviewPayload(BaseModel):
    candidate_id: uuid.UUID
    decision: str = Field(pattern="^(recommend_interview|request_more_candidates|approve|hold|reject)$")
    feedback: str = Field(min_length=1, max_length=5000)


class DepartmentManagerAssignmentPayload(BaseModel):
    department_id: uuid.UUID
    user_id: uuid.UUID
    is_active: bool = True


def _requirement_json(payload: RequirementPayload) -> dict[str, Any]:
    return payload.model_dump(exclude={"department_id", "plant_id", "title", "job_role", "number_of_positions", "experience_min_months", "experience_max_months", "status"})


def _department(db: Session, user: User, department_id: uuid.UUID) -> Department:
    row = db.scalar(select(Department).where(Department.id == department_id, Department.organization_id == user.organization_id))
    if not row:
        raise HTTPException(status_code=404, detail="Department not found")
    return row


def _is_organization_recruitment_admin(db: Session, user: User) -> bool:
    role_name = db.scalar(
        select(Role.name)
        .join(UserRole, and_(UserRole.role_id == Role.id, UserRole.organization_id == Role.organization_id))
        .where(UserRole.organization_id == user.organization_id, UserRole.user_id == user.id)
        .limit(1)
    )
    return bool(role_name and role_name.strip().lower() in {
        "super administrator",
        "organization administrator",
        "hr administrator",
    })


@router.get("/manager/assignments")
def list_my_department_assignments(
    user: User = Depends(require_permission("industrial_manager.review")),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(DepartmentManagerAssignment, Department.name)
        .join(Department, and_(Department.id == DepartmentManagerAssignment.department_id,
                               Department.organization_id == DepartmentManagerAssignment.organization_id))
        .where(DepartmentManagerAssignment.organization_id == user.organization_id,
               DepartmentManagerAssignment.user_id == user.id,
               DepartmentManagerAssignment.is_active.is_(True))
        .order_by(Department.name)
    ).all()
    return [{"id": assignment.id, "department_id": assignment.department_id,
             "department_name": department_name, "is_active": assignment.is_active,
             "created_at": assignment.created_at} for assignment, department_name in rows]


@router.post("/manager/assignments", status_code=201)
def assign_department_manager(
    payload: DepartmentManagerAssignmentPayload,
    user: User = Depends(require_permission("users.manage")),
    db: Session = Depends(get_db),
):
    _department(db, user, payload.department_id)
    assigned_user = db.scalar(select(User).where(User.id == payload.user_id,
                                                 User.organization_id == user.organization_id,
                                                 User.is_active.is_(True)))
    if not assigned_user:
        raise HTTPException(status_code=404, detail="Active user not found")
    assignment = db.scalar(select(DepartmentManagerAssignment).where(
        DepartmentManagerAssignment.organization_id == user.organization_id,
        DepartmentManagerAssignment.department_id == payload.department_id,
        DepartmentManagerAssignment.user_id == payload.user_id,
    ))
    if assignment:
        assignment.is_active = payload.is_active
        assignment.assigned_by = user.id
        action = "industrial.department_manager_assignment_updated"
    else:
        assignment = DepartmentManagerAssignment(
            organization_id=user.organization_id,
            department_id=payload.department_id,
            user_id=payload.user_id,
            assigned_by=user.id,
            is_active=payload.is_active,
        )
        db.add(assignment)
        action = "industrial.department_manager_assigned"
    db.flush()
    db.add(AuditLog(
        organization_id=user.organization_id,
        user_id=user.id,
        action=action,
        entity_type="department_manager_assignment",
        entity_id=assignment.id,
        after_data={"department_id": str(payload.department_id),
                    "assigned_user_id": str(payload.user_id),
                    "is_active": payload.is_active},
    ))
    db.commit()
    db.refresh(assignment)
    return {"id": assignment.id, "department_id": assignment.department_id,
            "user_id": assignment.user_id, "is_active": assignment.is_active}


@router.get("/overview")
def portal_overview(
    user: User = Depends(require_permission("vacancies.read")),
    db: Session = Depends(get_db),
):
    departments = db.scalars(select(Department).where(Department.organization_id == user.organization_id, Department.is_active.is_(True)).order_by(Department.name)).all()
    resume_count = db.scalar(select(func.count(ResumeDocument.id)).where(ResumeDocument.organization_id == user.organization_id)) or 0
    candidate_count = db.scalar(select(func.count(Candidate.id)).where(Candidate.organization_id == user.organization_id)) or 0
    active_requirements = db.scalar(select(func.count(RecruitmentRequirement.id)).where(
        RecruitmentRequirement.organization_id == user.organization_id,
        RecruitmentRequirement.status == "active",
    )) or 0
    shortlisted = db.scalar(select(func.count(DepartmentCandidateShortlist.id)).where(
        DepartmentCandidateShortlist.organization_id == user.organization_id,
        DepartmentCandidateShortlist.active.is_(True),
    )) or 0
    directory = []
    for department in departments:
        requirement_count = db.scalar(select(func.count(RecruitmentRequirement.id)).where(
            RecruitmentRequirement.organization_id == user.organization_id,
            RecruitmentRequirement.department_id == department.id,
            RecruitmentRequirement.status == "active",
        )) or 0
        department_shortlisted = db.scalar(select(func.count(DepartmentCandidateShortlist.id)).join(
            RecruitmentRequirement,
            and_(RecruitmentRequirement.id == DepartmentCandidateShortlist.requirement_id, RecruitmentRequirement.organization_id == DepartmentCandidateShortlist.organization_id),
        ).where(
            DepartmentCandidateShortlist.organization_id == user.organization_id,
            RecruitmentRequirement.department_id == department.id,
            DepartmentCandidateShortlist.active.is_(True),
        )) or 0
        directory.append({"id": department.id, "name": department.name, "code": department.code,
                          "active_requirements": requirement_count, "shortlisted": department_shortlisted})
    return {"total_resumes": resume_count, "total_candidates": candidate_count, "active_requirements": active_requirements,
            "shortlisted_candidates": shortlisted, "departments": directory}


@router.get("/requirements")
def list_requirements(
    department_id: uuid.UUID | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    user: User = Depends(require_permission("vacancies.read")),
    db: Session = Depends(get_db),
):
    stmt = select(RecruitmentRequirement).where(RecruitmentRequirement.organization_id == user.organization_id)
    if department_id:
        stmt = stmt.where(RecruitmentRequirement.department_id == department_id)
    if status_filter:
        stmt = stmt.where(RecruitmentRequirement.status == status_filter)
    rows = db.scalars(stmt.order_by(RecruitmentRequirement.updated_at.desc())).all()
    return [dict_requirement(row) for row in rows]


@router.post("/requirements", status_code=201)
def create_requirement(
    payload: RequirementPayload,
    user: User = Depends(require_permission("vacancies.manage")),
    db: Session = Depends(get_db),
):
    _department(db, user, payload.department_id)
    if payload.experience_max_months is not None and payload.experience_max_months < payload.experience_min_months:
        raise HTTPException(status_code=422, detail="Maximum experience must be greater than or equal to minimum experience")
    definition = _requirement_json(payload)
    row = RecruitmentRequirement(
        organization_id=user.organization_id,
        department_id=payload.department_id,
        plant_id=payload.plant_id,
        title=payload.title,
        job_role=payload.job_role,
        number_of_positions=payload.number_of_positions,
        experience_min_months=payload.experience_min_months,
        experience_max_months=payload.experience_max_months,
        status=payload.status,
        definition=definition,
        created_by=user.id,
        version=1,
    )
    db.add(row)
    db.flush()
    db.add(RequirementVersion(organization_id=user.organization_id, requirement_id=row.id, version=1, definition=definition, created_by=user.id))
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id, action="industrial.requirement_created", entity_type="industrial_requirement", entity_id=row.id, after_data={"title": row.title, "department_id": str(row.department_id)}))
    db.commit()
    db.refresh(row)
    return dict_requirement(row)


@router.patch("/requirements/{requirement_id}")
def update_requirement(
    requirement_id: uuid.UUID,
    payload: RequirementPayload,
    user: User = Depends(require_permission("vacancies.manage")),
    db: Session = Depends(get_db),
):
    row = db.scalar(select(RecruitmentRequirement).where(RecruitmentRequirement.id == requirement_id, RecruitmentRequirement.organization_id == user.organization_id))
    if not row:
        raise HTTPException(status_code=404, detail="Requirement not found")
    _department(db, user, payload.department_id)
    if payload.experience_max_months is not None and payload.experience_max_months < payload.experience_min_months:
        raise HTTPException(status_code=422, detail="Maximum experience must be greater than or equal to minimum experience")
    before = dict(row.definition)
    definition = _requirement_json(payload)
    row.department_id = payload.department_id
    row.plant_id = payload.plant_id
    row.title = payload.title
    row.job_role = payload.job_role
    row.number_of_positions = payload.number_of_positions
    row.experience_min_months = payload.experience_min_months
    row.experience_max_months = payload.experience_max_months
    row.status = payload.status
    row.definition = definition
    row.version += 1
    db.flush()
    db.add(RequirementVersion(organization_id=user.organization_id, requirement_id=row.id, version=row.version, definition=definition, created_by=user.id))
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id, action="industrial.requirement_updated", entity_type="industrial_requirement", entity_id=row.id, before_data=before, after_data=definition))
    db.commit()
    db.refresh(row)
    return dict_requirement(row)


@router.get("/requirements/{requirement_id}/versions")
def requirement_versions(requirement_id: uuid.UUID, user: User = Depends(require_permission("vacancies.read")), db: Session = Depends(get_db)):
    exists = db.scalar(select(RecruitmentRequirement.id).where(RecruitmentRequirement.id == requirement_id, RecruitmentRequirement.organization_id == user.organization_id))
    if not exists:
        raise HTTPException(status_code=404, detail="Requirement not found")
    rows = db.scalars(select(RequirementVersion).where(RequirementVersion.organization_id == user.organization_id, RequirementVersion.requirement_id == requirement_id).order_by(RequirementVersion.version.desc())).all()
    return [{"id": row.id, "version": row.version, "definition": row.definition, "created_at": row.created_at} for row in rows]


def dict_requirement(row: RecruitmentRequirement) -> dict[str, Any]:
    return {"id": row.id, "department_id": row.department_id, "plant_id": row.plant_id, "title": row.title,
            "job_role": row.job_role, "number_of_positions": row.number_of_positions,
            "experience_min_months": row.experience_min_months, "experience_max_months": row.experience_max_months,
            "status": row.status, "definition": row.definition, "version": row.version,
            "created_at": row.created_at, "updated_at": row.updated_at}


def _resume_text(job: DocumentProcessingJob | None) -> str:
    if not job or not job.extracted_data:
        return ""
    data = job.extracted_data
    parts = [str(field.get("value") or "") for field in data.get("fields", {}).values()]
    parts.extend(str(skill.get("name") or "") for skill in data.get("skills", []))
    return " ".join(parts).casefold()


@router.post("/requirements/{requirement_id}/discover")
def discover_and_evaluate(
    requirement_id: uuid.UUID,
    q: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    user: User = Depends(require_permission("candidates.read")),
    db: Session = Depends(get_db),
):
    requirement = db.scalar(select(RecruitmentRequirement).where(RecruitmentRequirement.id == requirement_id, RecruitmentRequirement.organization_id == user.organization_id))
    if not requirement:
        raise HTTPException(status_code=404, detail="Requirement not found")
    stmt = select(Candidate).where(Candidate.organization_id == user.organization_id)
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(or_(Candidate.full_name.ilike(pattern), Candidate.email.ilike(pattern), Candidate.current_company.ilike(pattern),
                              Candidate.highest_qualification.ilike(pattern)))
    candidates = db.scalars(stmt.order_by(Candidate.updated_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    definition = requirement.definition
    required_skills = [str(skill).casefold() for skill in definition.get("required_skills", [])]
    preferred_skills = [str(skill).casefold() for skill in definition.get("preferred_skills", [])]
    results = []
    for candidate in candidates:
        resume = db.scalar(select(ResumeDocument).where(
            ResumeDocument.organization_id == user.organization_id,
            ResumeDocument.candidate_id == candidate.id,
        ).order_by(ResumeDocument.version_number.desc()).limit(1))
        job = None
        if resume:
            job = db.scalar(select(DocumentProcessingJob).where(
                DocumentProcessingJob.organization_id == user.organization_id,
                DocumentProcessingJob.resume_document_id == resume.id,
            ).order_by(DocumentProcessingJob.created_at.desc()).limit(1))
        text = _resume_text(job)
        profile_text = " ".join([candidate.full_name or "", candidate.current_company or "", candidate.highest_qualification or "", text]).casefold()
        matched_required = [skill for skill in required_skills if skill in profile_text]
        missing_required = [skill for skill in required_skills if skill not in profile_text]
        matched_preferred = [skill for skill in preferred_skills if skill in profile_text]
        experience = candidate.total_experience_months or 0
        experience_met = experience >= requirement.experience_min_months
        score = 0.0
        if requirement.experience_min_months:
            score += 30 if experience_met else 5
        else:
            score += 30
        if required_skills:
            score += 50 * len(matched_required) / len(required_skills)
        else:
            score += 50
        if preferred_skills:
            score += 20 * len(matched_preferred) / len(preferred_skills)
        mandatory_failures = missing_required + ([] if experience_met else ["minimum experience"])
        if not resume or not job or job.status not in {"pending_review", "completed"}:
            category = "Insufficient information"
        elif mandatory_failures:
            category = "Does not currently meet mandatory criteria"
        elif missing_required == [] and experience_met:
            category = "Meets mandatory criteria"
        else:
            category = "Potential match requiring verification"
        evidence = []
        if resume:
            evidence.append({"resume_id": str(resume.id), "filename": resume.original_filename, "version": resume.version_number,
                             "processing_status": resume.processing_status})
        explanation = {"mandatory": mandatory_failures == [], "experience": {"candidate_months": experience,
                         "required_months": requirement.experience_min_months, "met": experience_met},
                       "matched_required_skills": matched_required, "missing_required_skills": missing_required,
                       "matched_preferred_skills": matched_preferred}
        evaluation = db.scalar(select(CandidateRequirementEvaluation).where(
            CandidateRequirementEvaluation.organization_id == user.organization_id,
            CandidateRequirementEvaluation.requirement_id == requirement.id,
            CandidateRequirementEvaluation.candidate_id == candidate.id,
            CandidateRequirementEvaluation.version == requirement.version,
        ))
        if evaluation:
            evaluation.match_score = round(score, 2)
            evaluation.match_category = category
            evaluation.mandatory_results = {"failures": mandatory_failures}
            evaluation.preferred_results = {"matched": matched_preferred}
            evaluation.explanation = explanation
            evaluation.evidence = {"resume": evidence}
            evaluation.resume_document_id = resume.id if resume else None
        else:
            evaluation = CandidateRequirementEvaluation(
                organization_id=user.organization_id, requirement_id=requirement.id, candidate_id=candidate.id,
                resume_document_id=resume.id if resume else None, version=requirement.version,
                match_score=round(score, 2), match_category=category,
                mandatory_results={"failures": mandatory_failures},
                preferred_results={"matched": matched_preferred}, explanation=explanation,
                evidence={"resume": evidence}, verified=False,
            )
            db.add(evaluation)
        db.flush()
        results.append({"candidate": {"id": candidate.id, "full_name": candidate.full_name, "email": candidate.email,
                                      "phone": candidate.phone, "current_company": candidate.current_company,
                                      "total_experience_months": candidate.total_experience_months,
                                      "highest_qualification": candidate.highest_qualification},
                        "evaluation_id": evaluation.id, "match_score": float(evaluation.match_score),
                        "match_category": category, "mandatory_results": {"failures": mandatory_failures},
                        "matched_skills": matched_required + matched_preferred,
                        "missing_skills": missing_required, "unknown_skills": [],
                        "evidence": evidence, "explanation": explanation})
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id, action="industrial.requirement_searched",
                    entity_type="industrial_requirement", entity_id=requirement.id,
                    after_data={"query": q, "candidate_count": len(results), "page": page}))
    db.commit()
    return {"requirement_id": requirement.id, "page": page, "page_size": page_size, "results": results}


@router.get("/requirements/{requirement_id}/shortlist")
def list_shortlist(requirement_id: uuid.UUID, user: User = Depends(require_permission("candidates.read")), db: Session = Depends(get_db)):
    rows = db.execute(
        select(DepartmentCandidateShortlist, Candidate.full_name, Candidate.email)
        .join(Candidate, and_(Candidate.id == DepartmentCandidateShortlist.candidate_id, Candidate.organization_id == DepartmentCandidateShortlist.organization_id))
        .where(DepartmentCandidateShortlist.organization_id == user.organization_id,
               DepartmentCandidateShortlist.requirement_id == requirement_id,
               DepartmentCandidateShortlist.active.is_(True))
        .order_by(DepartmentCandidateShortlist.updated_at.desc())
    ).all()
    return [{"id": row.id, "candidate_id": row.candidate_id, "candidate_name": name, "candidate_email": email,
             "stage": row.stage, "assigned_to": row.assigned_to, "reason": row.reason, "notes": row.notes,
             "created_at": row.created_at, "updated_at": row.updated_at} for row, name, email in rows]


@router.post("/requirements/{requirement_id}/shortlist", status_code=201)
def add_shortlist(requirement_id: uuid.UUID, payload: ShortlistPayload,
                  user: User = Depends(require_permission("vacancies.manage")), db: Session = Depends(get_db)):
    requirement = db.scalar(select(RecruitmentRequirement.id).where(RecruitmentRequirement.id == requirement_id, RecruitmentRequirement.organization_id == user.organization_id))
    candidate = db.scalar(select(Candidate.id).where(Candidate.id == payload.candidate_id, Candidate.organization_id == user.organization_id))
    if not requirement or not candidate:
        raise HTTPException(status_code=404, detail="Requirement or candidate not found")
    existing = db.scalar(select(DepartmentCandidateShortlist).where(
        DepartmentCandidateShortlist.organization_id == user.organization_id,
        DepartmentCandidateShortlist.requirement_id == requirement_id,
        DepartmentCandidateShortlist.candidate_id == payload.candidate_id,
        DepartmentCandidateShortlist.active.is_(True),
    ))
    if existing:
        raise HTTPException(status_code=409, detail="Candidate is already active on this requirement shortlist")
    row = DepartmentCandidateShortlist(organization_id=user.organization_id, requirement_id=requirement_id,
                                       candidate_id=payload.candidate_id, stage="Discovered",
                                       reason=payload.reason, active=True)
    db.add(row)
    db.flush()
    db.add(ShortlistStageHistory(organization_id=user.organization_id, shortlist_id=row.id, from_stage=None,
                                 to_stage="Discovered", reason=payload.reason, changed_by=user.id))
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id, action="industrial.candidate_shortlisted",
                    entity_type="department_candidate_shortlist", entity_id=row.id,
                    after_data={"requirement_id": str(requirement_id), "candidate_id": str(payload.candidate_id), "stage": "Discovered"}))
    db.commit()
    db.refresh(row)
    return {"id": row.id, "stage": row.stage, "candidate_id": row.candidate_id}


STAGES = {"Discovered", "Under Review", "Shortlisted", "Shared with Department", "Interview", "On Hold", "Rejected", "Selected"}


@router.patch("/shortlist/{shortlist_id}/stage")
def change_stage(shortlist_id: uuid.UUID, payload: StagePayload,
                 user: User = Depends(require_permission("vacancies.manage")), db: Session = Depends(get_db)):
    if payload.stage not in STAGES:
        raise HTTPException(status_code=422, detail="Invalid shortlist stage")
    row = db.scalar(select(DepartmentCandidateShortlist).where(DepartmentCandidateShortlist.id == shortlist_id, DepartmentCandidateShortlist.organization_id == user.organization_id))
    if not row:
        raise HTTPException(status_code=404, detail="Shortlist entry not found")
    before = row.stage
    row.stage = payload.stage
    if payload.stage == "Rejected":
        row.reason = payload.reason
    db.add(ShortlistStageHistory(organization_id=user.organization_id, shortlist_id=row.id, from_stage=before,
                                 to_stage=payload.stage, reason=payload.reason, changed_by=user.id))
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id, action="industrial.shortlist_stage_changed",
                    entity_type="department_candidate_shortlist", entity_id=row.id,
                    before_data={"stage": before}, after_data={"stage": payload.stage, "reason": payload.reason}))
    db.commit()
    db.refresh(row)
    return {"id": row.id, "stage": row.stage}


@router.post("/requirements/{requirement_id}/reviews", status_code=201)
def submit_manager_review(requirement_id: uuid.UUID, payload: ReviewPayload,
                          user: User = Depends(require_permission("industrial_manager.review")), db: Session = Depends(get_db)):
    requirement = db.scalar(select(RecruitmentRequirement).where(RecruitmentRequirement.id == requirement_id, RecruitmentRequirement.organization_id == user.organization_id))
    candidate = db.scalar(select(Candidate.id).where(Candidate.id == payload.candidate_id, Candidate.organization_id == user.organization_id))
    if not requirement or not candidate:
        raise HTTPException(status_code=404, detail="Requirement or candidate not found")
    if not _is_organization_recruitment_admin(db, user):
        assigned = db.scalar(select(DepartmentManagerAssignment.id).where(
            DepartmentManagerAssignment.organization_id == user.organization_id,
            DepartmentManagerAssignment.department_id == requirement.department_id,
            DepartmentManagerAssignment.user_id == user.id,
            DepartmentManagerAssignment.is_active.is_(True),
        ))
        if not assigned:
            raise HTTPException(status_code=403, detail="Department manager access is not assigned for this requirement")
    row = DepartmentManagerReview(organization_id=user.organization_id, requirement_id=requirement_id,
                                  candidate_id=payload.candidate_id, reviewer_id=user.id,
                                  decision=payload.decision, feedback=payload.feedback)
    db.add(row)
    db.flush()
    db.add(AuditLog(organization_id=user.organization_id, user_id=user.id, action="industrial.manager_review_submitted",
                    entity_type="department_manager_review", entity_id=row.id,
                    after_data={"requirement_id": str(requirement_id), "candidate_id": str(payload.candidate_id), "decision": payload.decision}))
    db.commit()
    db.refresh(row)
    return {"id": row.id, "decision": row.decision, "feedback": row.feedback, "created_at": row.created_at}
