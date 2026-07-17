from sqlalchemy.orm import Session
from app.models import ImageJob, JobStatus, get_utc_now
from app.services.validators.format_validator import check_format
from app.services.validators.resolution_validator import check_resolution
from app.services.validators.blur_validator import check_blur
from app.services.validators.face_validator import check_face
from app.services.validators.background_validator import check_background
from app.services.validators.brightness_validator import check_brightness
from app.services.validators.face_mesh_validator import check_face_mesh
from app.services.validators.glasses_validator import check_glasses

WEIGHTS = {
    "format_check":     0.07,
    "resolution_check": 0.10,
    "blur_check":       0.13,
    "face_check":       0.18,
    "face_mesh_check":  0.18,
    "glasses_check":    0.12,
    "background_check": 0.12,
    "brightness_check": 0.10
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
            check_blur(job.file_path),
            check_face(job.file_path),
            check_face_mesh(job.file_path),
            check_glasses(job.file_path),
            check_background(job.file_path),
            check_brightness(job.file_path)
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
