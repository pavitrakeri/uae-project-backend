import os
import shutil
import uuid
from pathlib import Path
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import settings
from app.models import ImageJob, JobStatus
from app.schemas import UploadResponse, JobReport
from app.services.pipeline import run_validation

router = APIRouter(prefix="/api/v1")

@router.post("/images/upload", response_model=UploadResponse)
def upload_image(file: UploadFile = File(...), db: Session = Depends(get_db)):
    filename = file.filename or "unknown"
    ext = Path(filename).suffix.lower()
    
    if ext not in {".jpg", ".jpeg", ".png"}:
        raise HTTPException(
            status_code=400, 
            detail="Unsupported file format. Only JPG, JPEG, and PNG are allowed."
        )
    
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
        status=JobStatus.UPLOADED
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    
    run_validation(job_id, db)
    
    db.refresh(job)
    
    return UploadResponse(
        job_id=job.id,
        status=job.status.value,
        message=f"Image processed. Check /api/v1/jobs/{job_id} for the full report."
    )

@router.get("/jobs/{job_id}", response_model=JobReport)
def get_job(job_id: str, db: Session = Depends(get_db)):
    job = db.query(ImageJob).filter(ImageJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@router.get("/jobs")
def list_jobs(db: Session = Depends(get_db)):
    jobs = db.query(ImageJob).order_by(ImageJob.created_at.desc()).limit(50).all()
    return [
        {
            "job_id": job.id,
            "filename": job.original_filename,
            "status": job.status.value,
            "score": job.compliance_score
        }
        for job in jobs
    ]
