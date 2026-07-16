from sqlalchemy.orm import Session
from app.models import ImageJob, JobStatus, get_utc_now
from app.services.validators.format_validator import check_format
from app.services.validators.resolution_validator import check_resolution
from app.services.validators.blur_validator import check_blur

WEIGHTS = {
    "format_check": 0.2,
    "resolution_check": 0.3,
    "blur_check": 0.5
}

def run_validation(job_id: str, db: Session):
    job = db.query(ImageJob).filter(ImageJob.id == job_id).first()
    if not job:
        return
    
    job.status = JobStatus.VALIDATING
    db.commit()
    
    try:
        results = [
            check_format(job.file_path),
            check_resolution(job.file_path),
            check_blur(job.file_path)
        ]
        
        score = sum(WEIGHTS.get(r.check_name, 0.0) * r.score for r in results)
        score = round(score, 1)
        
        issues = [r.message for r in results if not r.passed]
        
        job.validation_results = [r.model_dump() for r in results]
        job.issues_detected = issues
        job.compliance_score = score
        job.status = JobStatus.PASSED if not issues else JobStatus.FAILED
        job.completed_at = get_utc_now()
        
        db.commit()
        
    except Exception as e:
        job.status = JobStatus.ERROR
        job.issues_detected = [f"Processing error: {str(e)}"]
        job.completed_at = get_utc_now()
        db.commit()
