import os
import shutil
import uuid
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import settings
from app.models import ImageJob, JobStatus, User
from app.schemas import UploadResponse, JobReport, AnalyticsResponse
from sqlalchemy import func
from collections import Counter
from app.services.pipeline import run_validation, run_correction
from app.api.auth import get_current_user

router = APIRouter(prefix="/api/v1")

@router.post("/images/upload", response_model=UploadResponse, tags=["Images"],
    summary="Upload & Validate a Visa Photo",
    response_description="Job ID and initial status. Poll GET /jobs/{job_id} for the full report."
)
async def upload_image(
    file: UploadFile = File(...), 
    webhook_url: Optional[str] = Form(None),
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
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
        status=JobStatus.UPLOADED,
        user_id=current_user.id,
        webhook_url=webhook_url
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    
    await run_validation(job_id, db)
    
    db.refresh(job)
    
    from app.services.storage import upload_to_supabase
    ext_save = Path(final_file_path).suffix
    supabase_url = upload_to_supabase(final_file_path, f"{job_id}{ext_save}")
    if supabase_url:
        job.file_path = supabase_url
        db.commit()
    
    return UploadResponse(
        job_id=job.id,
        status=job.status.value,
        message=f"Image processed. Check /api/v1/jobs/{job_id} for the full report."
    )

@router.post("/jobs/{job_id}/correct", response_model=JobReport, tags=["Jobs"],
    summary="Trigger AI Auto-Correction",
    response_description="The updated job report after AI correction is applied."
)
async def correct_job(job_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Triggered when the user consents to AI auto-correction."""
    job = db.query(ImageJob).filter(ImageJob.id == job_id, ImageJob.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if not job.can_be_corrected:
        raise HTTPException(status_code=400, detail="This job cannot be auto-corrected")
    await run_correction(job_id, db)
    db.refresh(job)
    return job

@router.post("/jobs/{job_id}/reject", response_model=JobReport, tags=["Jobs"],
    summary="Reject a Job & Delete Images",
    response_description="The updated job with FAILED status. Images are deleted from storage."
)
async def reject_job(job_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Triggered when the user rejects a job, automatically deleting the images from Supabase."""
    job = db.query(ImageJob).filter(ImageJob.id == job_id, ImageJob.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    from app.services.storage import delete_from_supabase
    
    # Delete from Supabase if it's a URL
    if job.file_path and job.file_path.startswith("http"):
        delete_from_supabase(job.file_path)
        
    if job.corrected_file_path and job.corrected_file_path.startswith("http"):
        delete_from_supabase(job.corrected_file_path)
        
    job.status = JobStatus.FAILED
    db.commit()
    db.refresh(job)
    return job

@router.get("/jobs/{job_id}", response_model=JobReport, tags=["Jobs"],
    summary="Get Full Job Report",
    response_description="Complete validation report including all check results and extracted data."
)
def get_job(job_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    job = db.query(ImageJob).filter(ImageJob.id == job_id, ImageJob.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@router.get("/jobs", tags=["Jobs"],
    summary="List All Jobs",
    response_description="Paginated list of your submission history."
)
def list_jobs(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    jobs = db.query(ImageJob).filter(ImageJob.user_id == current_user.id).order_by(ImageJob.created_at.desc()).limit(50).all()
    return [
        {
            "job_id": job.id,
            "filename": job.original_filename,
            "status": job.status.value,
            "score": job.compliance_score
        }
        for job in jobs
    ]

@router.get("/analytics", response_model=AnalyticsResponse, tags=["Analytics"],
    summary="Get Aggregate Analytics",
    response_description="Overall stats: pass rate, average score, top failure reasons."
)
def get_analytics(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    base_query = db.query(ImageJob).filter(ImageJob.user_id == current_user.id)
    total = base_query.count()
    if total == 0:
        return AnalyticsResponse(
            total_submissions=0, pass_rate=0.0, average_compliance_score=0.0,
            auto_correction_rate=0.0, top_failure_reasons=[]
        )
    
    passed_count = base_query.filter(ImageJob.status == JobStatus.PASSED).count()
    pass_rate = (passed_count / total) * 100

    avg_score = base_query.with_entities(func.avg(ImageJob.compliance_score)).scalar() or 0.0
    
    auto_corrected_count = base_query.filter(ImageJob.auto_corrected == True).count()
    auto_correction_rate = (auto_corrected_count / passed_count) * 100 if passed_count > 0 else 0.0

    # Get failure reasons
    failed_jobs = base_query.filter(ImageJob.status == JobStatus.FAILED).all()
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
