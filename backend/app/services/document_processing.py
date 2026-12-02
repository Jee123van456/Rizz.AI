import logging
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.models import AuditLog, ResumeDocument
from app.models.security import DocumentProcessingJob
from app.services.resume_parser import parse_resume

logger = logging.getLogger("rizz.documents")


def private_storage_path(storage_key: str) -> Path:
    root = Path(settings.PRIVATE_STORAGE_ROOT).resolve()
    target = (root / storage_key).resolve()
    if root not in target.parents:
        raise ValueError("Invalid private storage key")
    return target


def process_resume_job(job_id) -> None:
    db: Session = SessionLocal()
    try:
        job = db.scalar(select(DocumentProcessingJob).where(DocumentProcessingJob.id == job_id))
        if not job or job.status not in {"queued", "failed"}:
            return
        job.status = "processing"
        job.error_code = None
        job.attempts += 1
        db.commit()
        organization_id = job.organization_id
        resume = db.scalar(select(ResumeDocument).where(
            ResumeDocument.id == job.resume_document_id,
            ResumeDocument.organization_id == organization_id,
        ))
        if not resume:
            raise ValueError("Resume record is unavailable")
        path = private_storage_path(resume.storage_key)
        extracted = parse_resume(path.read_bytes(), resume.original_filename, resume.mime_type)
        job.extracted_data = extracted
        job.status = extracted["status"]
        resume.processing_status = extracted["status"]
        db.add(AuditLog(
            organization_id=organization_id,
            user_id=resume.uploaded_by,
            action="resume.parse_completed",
            entity_type="resume_document",
            entity_id=resume.id,
            after_data={"status": job.status, "fields_found": sorted(extracted.get("fields", {}))},
        ))
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Resume processing failed for job %s", job_id)
        job = db.scalar(select(DocumentProcessingJob).where(DocumentProcessingJob.id == job_id))
        if job:
            job.status = "failed"
            job.error_code = "processing_failed"
            resume = db.scalar(select(ResumeDocument).where(
                ResumeDocument.id == job.resume_document_id,
                ResumeDocument.organization_id == job.organization_id,
            ))
            if resume:
                resume.processing_status = "failed"
                db.add(AuditLog(
                    organization_id=job.organization_id,
                    user_id=resume.uploaded_by,
                    action="resume.parse_failed",
                    entity_type="resume_document",
                    entity_id=resume.id,
                    after_data={"error_code": "processing_failed"},
                ))
            db.commit()
    finally:
        db.close()
