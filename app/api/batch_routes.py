import os
import shutil
import uuid
import asyncio
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import settings
from app.models import ImageJob, JobStatus
from app.api.auth import get_current_user
from app.models import User
from app.services.pipeline import run_validation

router = APIRouter(prefix="/api/v1")


async def _process_single(file: UploadFile, webhook_url: Optional[str], db: Session, user_id: str) -> dict:
    """Process one file: save it, create DB record, validate it, and return a summary."""
    filename = file.filename or "unknown"
    ext = Path(filename).suffix.lower()

    if ext not in {".jpg", ".jpeg", ".png"}:
        return {
            "filename": filename,
            "job_id": None,
            "status": "ERROR",
            "error": "Unsupported format. Only JPG and PNG are allowed."
        }

    job_id = str(uuid.uuid4())
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    file_path = os.path.join(settings.UPLOAD_DIR, f"{job_id}{ext}")

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    finally:
        file.file.close()

    job = ImageJob(
        id=job_id,
        original_filename=filename,
        file_path=file_path,
        status=JobStatus.UPLOADED,
        user_id=user_id,
        webhook_url=webhook_url
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    await run_validation(job_id, db)
    db.refresh(job)

    return {
        "filename": filename,
        "job_id": job_id,
        "status": job.status.value,
        "score": job.compliance_score
    }


@router.post(
    "/images/batch-upload",
    tags=["Images"],
    summary="Batch Upload & Validate Multiple Visa Photos",
    response_description="List of results for each uploaded file, with job ID and status."
)
async def batch_upload(
    files: List[UploadFile] = File(...),
    webhook_url: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Upload and validate up to **10 images** simultaneously.
    Each file is validated through the full 9-layer ICAO compliance pipeline concurrently.
    Results and extracted passport data are dispatched via webhook (if provided) for each file.
    """
    if len(files) > 10:
        raise HTTPException(status_code=400, detail="Maximum 10 files per batch upload.")

    tasks = [
        _process_single(f, webhook_url, db, current_user.id)
        for f in files
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    output = []
    for r in results:
        if isinstance(r, Exception):
            output.append({"filename": "unknown", "job_id": None, "status": "ERROR", "error": str(r)})
        else:
            output.append(r)

    passed = sum(1 for r in output if r.get("status") == "PASSED")
    failed = sum(1 for r in output if r.get("status") == "FAILED")

    return {
        "total": len(output),
        "passed": passed,
        "failed": failed,
        "results": output
    }
