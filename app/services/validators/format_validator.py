from PIL import Image
from app.schemas import CheckResult
from app.config import settings

def check_format(file_path: str) -> CheckResult:
    try:
        with Image.open(file_path) as img:
            img.verify()
    except Exception as e:
        return CheckResult(
            check_name="format_check",
            passed=False,
            score=0.0,
            fixable=False,
            message="File is corrupt or not a valid image",
            details={"error": str(e)}
        )
    
    with Image.open(file_path) as img:
        img_format = img.format.upper() if img.format else "UNKNOWN"
    
    allowed = [f.upper() for f in settings.ALLOWED_FORMATS]
    
    if img_format in allowed:
        return CheckResult(
            check_name="format_check",
            passed=True,
            score=100.0,
            fixable=True,
            message="Valid image format",
            details={"format": img_format}
        )
    else:
        return CheckResult(
            check_name="format_check",
            passed=False,
            score=0.0,
            fixable=True,
            message=f"Invalid format: {img_format}. Allowed: {allowed}",
            details={"format": img_format}
        )
