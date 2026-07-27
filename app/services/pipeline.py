import asyncio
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
from app.services.validators.ocr_validator import check_ocr_readability

from app.schemas import CheckResult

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

def _safe_run(check_fn, file_path: str) -> CheckResult:
    """Run a validator safely — if it crashes, return a graceful error result."""
    try:
        return check_fn(file_path)
    except Exception as e:
        return CheckResult(
            check_name=check_fn.__name__,
            passed=False,
            score=0.0,
            fixable=False,
            message="Check encountered an unexpected error",
            details={"error": str(e)}
        )

def run_local_checks(file_path: str) -> list:
    """Run all validators sequentially. Each is isolated so one crash never kills the rest."""
    return [
        _safe_run(check_format,           file_path),
        _safe_run(check_resolution,       file_path),
        _safe_run(check_blur,             file_path),
        _safe_run(check_face,             file_path),
        _safe_run(check_face_mesh,        file_path),
        _safe_run(check_glasses,          file_path),
        _safe_run(check_background,       file_path),
        _safe_run(check_brightness,       file_path),
        _safe_run(check_ocr_readability,  file_path),
    ]


async def run_checks_async(file_path: str) -> list:
    """Run the network-bound AI Vision check concurrently with the CPU-bound mathematical checks."""
    results = []
    ai_task = None

    try:
        from app.services.validators.ai_vision_validator import check_ai_vision
        # Run OpenAI network call in a separate thread
        ai_task = asyncio.to_thread(check_ai_vision, file_path)
    except Exception:
        pass  # Silently skip if OpenAI is unavailable

    # Run OpenCV/CPU checks in a separate thread so it doesn't block the async event loop
    local_task = asyncio.to_thread(run_local_checks, file_path)

    if ai_task:
        # Wait for both to finish concurrently!
        # The 5 second network wait is perfectly hidden behind the CPU processing time.
        vision_result, local_results = await asyncio.gather(ai_task, local_task)
        results.append(vision_result)
        results.extend(local_results)
    else:
        local_results = await local_task
        results.extend(local_results)

    return results


async def run_validation(job_id: str, db: Session):
    """
    Validates the image asynchronously and saves results to the DB.
    """
    job = db.query(ImageJob).filter(ImageJob.id == job_id).first()
    if not job:
        return

    job.status = JobStatus.VALIDATING
    db.commit()

    try:
        results = await run_checks_async(job.file_path)
        # Base score calculation from weighted checks
        score = round(sum(WEIGHTS.get(r.check_name, 0.0) * r.score for r in results), 1)
        
        # Penalize if any non-weighted check (like AI Vision or OCR) fails
        for r in results:
            if not r.passed and r.check_name not in WEIGHTS:
                score -= 25.0
                
        # Ensure score stays between 0 and 100
        score = max(0.0, min(100.0, score))
        
        issues = [r.message for r in results if not r.passed]

        failed_checks = [r for r in results if not r.passed]
        can_be_corrected = bool(failed_checks) and all(r.fixable for r in failed_checks)

        job.validation_results = [r.model_dump() for r in results]
        job.issues_detected = issues
        job.compliance_score = score
        job.can_be_corrected = can_be_corrected
        job.status = JobStatus.PASSED if not issues else JobStatus.FAILED
        job.completed_at = get_utc_now()

        db.commit()

    except Exception as e:
        job.status = JobStatus.ERROR
        job.issues_detected = [f"Processing error: {str(e)}"]
        job.completed_at = get_utc_now()
        db.commit()


async def run_correction(job_id: str, db: Session):
    """
    Called after the user consents to correction.
    Applies auto-corrector, re-validates concurrently, and saves updated results.
    """
    job = db.query(ImageJob).filter(ImageJob.id == job_id).first()
    if not job:
        return

    try:
        from app.services.auto_corrector import auto_correct_image
        from app.services.storage import download_from_supabase, upload_to_supabase
        import os
        from app.config import settings

        failed_check_names = [r["check_name"] for r in (job.validation_results or []) if not r["passed"]]
        
        local_file_path = job.file_path
        if str(job.file_path).startswith("http"):
            # Download it to temp file first
            ext = os.path.splitext(job.file_path)[1].split('?')[0] or '.jpg'
            local_file_path = os.path.join(settings.UPLOAD_DIR, f"temp_{job.id}{ext}")
            download_from_supabase(job.file_path, local_file_path)

        # Run the CPU-heavy auto_correct in a thread
        new_file_path = await asyncio.to_thread(auto_correct_image, local_file_path, failed_check_names)

        if new_file_path != job.file_path:
            job.auto_corrected = True
            job.corrected_file_path = new_file_path

            # Re-validate the corrected image asynchronously
            results = await run_checks_async(new_file_path)
            # Base score calculation from weighted checks
            score = round(sum(WEIGHTS.get(r.check_name, 0.0) * r.score for r in results), 1)
            
            # Penalize if any non-weighted check (like AI Vision or OCR) fails
            for r in results:
                if not r.passed and r.check_name not in WEIGHTS:
                    score -= 25.0
                    
            # Ensure score stays between 0 and 100
            score = max(0.0, min(100.0, score))
            
            issues = [r.message for r in results if not r.passed]

            job.validation_results = [r.model_dump() for r in results]
            job.issues_detected = issues
            job.compliance_score = score
            job.can_be_corrected = False  # Already corrected
            job.status = JobStatus.PASSED if not issues else JobStatus.FAILED
            job.completed_at = get_utc_now()
            
            # Upload the new corrected file to Supabase
            ext = os.path.splitext(new_file_path)[1]
            corrected_supabase_url = upload_to_supabase(new_file_path, f"{job_id}_corrected{ext}")
            if corrected_supabase_url:
                job.corrected_file_path = corrected_supabase_url

        db.commit()

    except Exception as e:
        job.issues_detected = (job.issues_detected or []) + [f"Correction error: {str(e)}"]
        db.commit()
