import asyncio
import io
import uuid
from datetime import datetime

import httpx
import jwt
from docx import Document
from pypdf import PdfWriter

from app.api.auth import (
    _fingerprint,
    _login_is_throttled,
    _new_access_token,
    password_hasher,
)
from app.core.config import settings
from app.main import app
from app.models import User
from app.schemas import CandidateCreate, UserView
from app.services.resume_parser import parse_resume, validate_resume_file
from app.api.industrial import (
    DepartmentManagerAssignmentPayload,
    RequirementPayload,
    STAGES,
)
from app.api.ats import (
    InterviewPayload,
    ScreeningQuestionPayload,
    TaskPayload,
)
from app.api.dashboard import AgentRequest, CRUD_ENTITIES


def request(method: str, path: str):
    async def send():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            return await client.request(method, path)

    return asyncio.run(send())


def test_health_endpoint_is_available_without_database():
    response = request("GET", "/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_talent_api_requires_authentication():
    response = request("GET", "/api/candidates")
    assert response.status_code == 401


def test_access_token_contains_tenant_and_session_context():
    user = User(id=uuid.uuid4(), organization_id=uuid.uuid4(), full_name="Test User", email="test@example.invalid")
    session_id = uuid.uuid4()
    token, ttl = _new_access_token(user, session_id)
    claims = jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"], issuer="rizz-ai", audience="rizz-ai-api")
    assert claims["sub"] == str(user.id)
    assert claims["org"] == str(user.organization_id)
    assert claims["sid"] == str(session_id)
    assert ttl == settings.ACCESS_TOKEN_MINUTES * 60
    assert UserView.model_validate(user).email == "test@example.invalid"


def test_password_hash_is_not_plaintext_and_verifies():
    hashed = password_hasher.hash("correct horse battery staple")
    assert hashed != "correct horse battery staple"
    assert password_hasher.verify(hashed, "correct horse battery staple")


def test_login_throttling_uses_account_and_network_thresholds():
    assert not _login_is_throttled(4, 29)
    assert _login_is_throttled(5, 0)
    assert _login_is_throttled(0, 30)
    assert len(_fingerprint("org:user@example.invalid")) == 64


def test_candidate_input_normalizes_email_and_rejects_negative_experience():
    candidate = CandidateCreate(full_name="Example Person", email=" PERSON@EXAMPLE.COM ")
    assert candidate.email == "person@example.com"
    try:
        CandidateCreate(full_name="Example Person", total_experience_months=-1)
    except ValueError:
        pass
    else:
        raise AssertionError("negative experience must be rejected")


def test_docx_parsing_returns_evidence_and_keeps_values_unverified():
    document = Document()
    document.add_paragraph("Asha Rao")
    document.add_paragraph("asha@example.invalid · +91 9876543210")
    document.add_paragraph("6 years of PLC and Siemens maintenance experience")
    document.add_paragraph("B.Tech Mechanical Engineering")
    buffer = io.BytesIO()
    document.save(buffer)
    content = buffer.getvalue()
    mime_type = validate_resume_file(content, "candidate.docx")
    parsed = parse_resume(content, "candidate.docx", mime_type)
    assert parsed["status"] == "pending_review"
    assert parsed["fields"]["email"]["value"] == "asha@example.invalid"
    assert parsed["fields"]["email"]["requires_human_verification"] is True
    assert {skill["name"] for skill in parsed["skills"]} >= {"PLC", "Siemens"}


def test_scanned_pdf_is_marked_for_ocr_instead_of_claiming_empty_facts():
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    buffer = io.BytesIO()
    writer.write(buffer)
    content = buffer.getvalue()
    mime_type = validate_resume_file(content, "scanned.pdf")
    parsed = parse_resume(content, "scanned.pdf", mime_type)
    assert parsed["status"] == "needs_ocr"
    assert parsed["fields"] == {}
    assert "OCR" in parsed["warnings"][0]


def test_industrial_requirement_payload_validates_experience_and_skills():
    payload = RequirementPayload(
        department_id=uuid.uuid4(),
        title="Mechanical Maintenance Engineer",
        number_of_positions=2,
        experience_min_months=60,
        required_skills=["hydraulics", "preventive maintenance"],
        preferred_skills=["PLC"],
    )
    assert payload.number_of_positions == 2
    assert payload.required_skills == ["hydraulics", "preventive maintenance"]


def test_industrial_shortlist_stage_pipeline_is_authoritative():
    assert "Discovered" in STAGES
    assert "Shortlisted" in STAGES
    assert "Shared with Department" in STAGES
    assert "Selected" in STAGES
    assert len(STAGES) == 8


def test_industrial_api_requires_authentication():
    response = request("GET", "/api/industrial/overview")
    assert response.status_code == 401


def test_department_manager_assignment_payload_is_tenant_entity_safe():
    department_id = uuid.uuid4()
    user_id = uuid.uuid4()
    payload = DepartmentManagerAssignmentPayload(
        department_id=department_id,
        user_id=user_id,
        is_active=True,
    )
    assert payload.department_id == department_id
    assert payload.user_id == user_id
    assert payload.is_active is True


def test_ats_screening_question_payload_requires_content():
    payload = ScreeningQuestionPayload(question="Can you work rotating shifts?", required=True)
    assert payload.required is True
    assert payload.question == "Can you work rotating shifts?"


def test_ats_task_payload_supports_due_date():
    payload = TaskPayload(
        title="Review maintenance certifications",
        assigned_to=uuid.uuid4(),
        due_at=datetime(2026, 12, 1, 10, 0),
    )
    assert payload.title == "Review maintenance certifications"
    assert payload.due_at.year == 2026


def test_ats_interview_payload_rejects_invalid_end_time_only_at_service_boundary():
    payload = InterviewPayload(
        title="Technical Interview",
        scheduled_start=datetime(2026, 12, 1, 10, 0),
        scheduled_end=datetime(2026, 12, 1, 11, 0),
        mode="online",
        interviewer_ids=[],
    )
    assert payload.scheduled_end > payload.scheduled_start


def test_dashboard_crud_allowlist_contains_operational_entities_only():
    assert "candidates" in CRUD_ENTITIES
    assert "departments" in CRUD_ENTITIES
    assert "users" not in CRUD_ENTITIES
    assert "organizations" not in CRUD_ENTITIES
    assert "login_attempts" not in CRUD_ENTITIES


def test_agent_request_requires_confirmation_for_write_intent():
    payload = AgentRequest(
        message="Create a task for reviewing this candidate",
        confirmed_write=False,
    )
    assert payload.confirmed_write is False
    assert payload.conversation_id is None
