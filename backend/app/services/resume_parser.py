import io
import re
import zipfile
from pathlib import Path
from typing import Any

from docx import Document
from pypdf import PdfReader

SKILL_TERMS = (
    "PLC", "Siemens", "Allen-Bradley", "SCADA", "AutoCAD", "SolidWorks",
    "mechanical maintenance", "electrical maintenance", "hydraulics", "pneumatics",
    "preventive maintenance", "predictive maintenance", "CNC", "MIG welding",
    "TIG welding", "forklift", "crane", "boiler", "furnace", "rolling mill",
    "steel manufacturing", "manufacturing", "quality control", "Lean", "Six Sigma",
)
EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
PHONE_RE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)")
EXPERIENCE_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*\+?\s*(years?|yrs?|months?)\b", re.IGNORECASE)


def validate_resume_file(content: bytes, filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf" and content.startswith(b"%PDF-"):
        return "application/pdf"
    if suffix != ".docx" or not content.startswith(b"PK\x03\x04"):
        raise ValueError("Only valid PDF and DOCX documents are accepted")
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            names = set(archive.namelist())
            if "[Content_Types].xml" not in names or "word/document.xml" not in names:
                raise ValueError("Only valid PDF and DOCX documents are accepted")
            if len(names) > 500 or sum(item.file_size for item in archive.infolist()) > 50 * 1024 * 1024:
                raise ValueError("DOCX archive exceeds safe expansion limits")
    except zipfile.BadZipFile as exc:
        raise ValueError("Only valid PDF and DOCX documents are accepted") from exc
    return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _source_reference(pages: list[str], value: str) -> str:
    needle = value.casefold()
    for page_number, page in enumerate(pages, start=1):
        if needle in page.casefold():
            return f"page {page_number}"
    return "document text"


def _field(value: str | None, confidence: float, source: str | None) -> dict[str, Any]:
    return {"value": value, "confidence": confidence if value else 0.0, "source_reference": source if value else None, "requires_human_verification": True}


def _parse_fields(pages: list[str]) -> dict[str, Any]:
    full_text = "\n".join(pages)
    email_match = EMAIL_RE.search(full_text)
    phone_match = PHONE_RE.search(full_text)
    experience_match = EXPERIENCE_RE.search(full_text)
    experience_months = None
    if experience_match:
        amount = float(experience_match.group(1))
        unit = experience_match.group(2).lower()
        experience_months = round(amount * (1 if unit.startswith("month") else 12))

    name = None
    for line in full_text.splitlines():
        cleaned = " ".join(line.split()).strip(" |,;:-")
        if not cleaned or EMAIL_RE.search(cleaned) or PHONE_RE.search(cleaned):
            continue
        if any(term in cleaned.casefold() for term in ("resume", "curriculum vitae", "phone", "email", "linkedin", "address")):
            continue
        words = cleaned.split()
        if 2 <= len(words) <= 5 and all(re.fullmatch(r"[A-Za-z][A-Za-z'.-]*", word) for word in words):
            name = cleaned
            break

    fields: dict[str, Any] = {}
    fields["full_name"] = _field(name, 0.55, _source_reference(pages, name) if name else None)
    fields["email"] = _field(email_match.group(0).lower() if email_match else None, 0.99, _source_reference(pages, email_match.group(0)) if email_match else None)
    fields["phone"] = _field(phone_match.group(0) if phone_match else None, 0.8, _source_reference(pages, phone_match.group(0)) if phone_match else None)
    fields["experience_months"] = _field(str(experience_months) if experience_months is not None else None, 0.65, _source_reference(pages, experience_match.group(0)) if experience_match else None)
    education = re.search(r"\b(Ph\.?D|M\.?Tech|B\.?Tech|B\.?E\.?|M\.?E\.?|MBA|Bachelor(?:'s)?|Master(?:'s)?|Diploma)\b[^\n,;]*", full_text, re.IGNORECASE)
    fields["education"] = _field(education.group(0).strip() if education else None, 0.65, _source_reference(pages, education.group(0)) if education else None)

    skills = []
    for term in SKILL_TERMS:
        match = re.search(rf"(?<!\w){re.escape(term)}(?!\w)", full_text, re.IGNORECASE)
        if match:
            skills.append({
                "name": term,
                "confidence": 0.72,
                "source_reference": _source_reference(pages, match.group(0)),
                "requires_human_verification": True,
            })
    return {
        "fields": fields,
        "skills": skills,
        "warnings": ["Extracted values are suggestions. Verify them against the source document before updating a candidate profile."],
    }


def parse_resume(content: bytes, filename: str, mime_type: str) -> dict[str, Any]:
    if mime_type == "application/pdf":
        reader = PdfReader(io.BytesIO(content), strict=False)
        pages = [(page.extract_text() or "")[:100_000] for page in reader.pages[:100]]
    elif mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        doc = Document(io.BytesIO(content))
        paragraphs = [paragraph.text for paragraph in doc.paragraphs]
        paragraphs.extend(cell.text for table in doc.tables for row in table.rows for cell in row.cells)
        pages = ["\n".join(paragraphs)[:1_000_000]]
    else:
        raise ValueError("Unsupported resume document type")
    if not any(page.strip() for page in pages):
        return {"status": "needs_ocr", "fields": {}, "skills": [], "warnings": ["No selectable text was found. OCR requires an approved provider and has not run."]}
    extracted = _parse_fields(pages)
    extracted["status"] = "pending_review"
    extracted["document_name"] = Path(filename).name[:255]
    return extracted
