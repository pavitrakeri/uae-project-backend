import os
import shutil
import uuid
from pathlib import Path
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import settings
from app.models import ImageJob, JobStatus
from app.schemas import UploadResponse, JobReport, AnalyticsResponse
from sqlalchemy import func
from collections import Counter
from app.services.pipeline import run_validation, run_correction

router = APIRouter(prefix="/api/v1")

@router.post("/images/upload", response_model=UploadResponse)
async def upload_image(file: UploadFile = File(...), db: Session = Depends(get_db)):
    filename = file.filename or "unknown"
    ext = Path(filename).suffix.lower()
    
    if ext not in {".jpg", ".jpeg", ".png", ".pdf"}:
        raise HTTPException(
            status_code=400, 
            detail="Unsupported file format. Only JPG, JPEG, PNG, and PDF are allowed."
        )
    
    job_id = str(uuid.uuid4())
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    temp_file_path = os.path.join(settings.UPLOAD_DIR, f"{job_id}{ext}")
    
    try:
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    finally:
        file.file.close()
        
    final_file_path = temp_file_path
    
    if ext == ".pdf":
        try:
            import fitz
            doc = fitz.open(temp_file_path)
            if len(doc) == 0:
                raise HTTPException(status_code=400, detail="PDF document is empty.")
            
            # Extract first page
            page = doc.load_page(0)
            
            # Render at ~144 DPI (zoom=2.0)
            mat = fitz.Matrix(2.0, 2.0)
            pix = page.get_pixmap(matrix=mat)
            
            final_file_path = os.path.join(settings.UPLOAD_DIR, f"{job_id}.jpg")
            pix.save(final_file_path)
            doc.close()
            
            # Clean up the original PDF to save space
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to extract PDF page: {str(e)}")
            
    job = ImageJob(
        id=job_id,
        original_filename=filename,
        file_path=final_file_path,
        status=JobStatus.UPLOADED
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    
    await run_validation(job_id, db)
    
    db.refresh(job)
    
    return UploadResponse(
        job_id=job.id,
        status=job.status.value,
        message=f"Image processed. Check /api/v1/jobs/{job_id} for the full report."
    )

@router.post("/jobs/{job_id}/correct", response_model=JobReport)
async def correct_job(job_id: str, db: Session = Depends(get_db)):
    """Triggered when the user consents to AI auto-correction."""
    job = db.query(ImageJob).filter(ImageJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if not job.can_be_corrected:
        raise HTTPException(status_code=400, detail="This job cannot be auto-corrected")
    await run_correction(job_id, db)
    db.refresh(job)
    return job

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

@router.get("/analytics", response_model=AnalyticsResponse)
def get_analytics(db: Session = Depends(get_db)):
    total = db.query(ImageJob).count()
    if total == 0:
        return AnalyticsResponse(
            total_submissions=0, pass_rate=0.0, average_compliance_score=0.0,
            auto_correction_rate=0.0, top_failure_reasons=[]
        )
    
    passed_count = db.query(ImageJob).filter(ImageJob.status == JobStatus.PASSED).count()
    pass_rate = (passed_count / total) * 100

    avg_score = db.query(func.avg(ImageJob.compliance_score)).scalar() or 0.0
    
    auto_corrected_count = db.query(ImageJob).filter(ImageJob.auto_corrected == True).count()
    auto_correction_rate = (auto_corrected_count / passed_count) * 100 if passed_count > 0 else 0.0

    # Get failure reasons
    failed_jobs = db.query(ImageJob).filter(ImageJob.status == JobStatus.FAILED).all()
    issues_counter = Counter()
    for job in failed_jobs:
        if job.issues_detected:
            for issue in job.issues_detected:
                issues_counter[issue] += 1
                
    top_issues = [
        {"issue": issue, "count": count}
        for issue, count in issues_counter.most_common(5)
    ]
    
    return AnalyticsResponse(
        total_submissions=total,
        pass_rate=pass_rate,
        average_compliance_score=avg_score,
        auto_correction_rate=auto_correction_rate,
        top_failure_reasons=top_issues
    )
