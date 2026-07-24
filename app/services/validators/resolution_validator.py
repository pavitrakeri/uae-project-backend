import os
from PIL import Image
from app.schemas import CheckResult
from app.config import settings

def check_resolution(file_path: str) -> CheckResult:
    try:
        with Image.open(file_path) as img:
            width, height = img.size
    except Exception as e:
        return CheckResult(
            check_name="resolution_check",
            passed=False,
            score=0.0,
            fixable=False,
            message="Could not read image dimensions",
            details={"error": str(e)}
        )

    file_size_kb = os.path.getsize(file_path) / 1024
    file_size_mb = file_size_kb / 1024

    issues = []
    if width < settings.MIN_WIDTH or height < settings.MIN_HEIGHT:
        issues.append(f"Dimensions ({width}x{height}) below minimum ({settings.MIN_WIDTH}x{settings.MIN_HEIGHT})")
    if file_size_kb < settings.MIN_FILE_SIZE_KB:
        issues.append(f"File size ({file_size_kb:.2f}KB) below minimum ({settings.MIN_FILE_SIZE_KB}KB)")
    if file_size_mb > settings.MAX_FILE_SIZE_MB:
        issues.append(f"File size ({file_size_mb:.2f}MB) above maximum ({settings.MAX_FILE_SIZE_MB}MB)")

    passed = len(issues) == 0
    score = 100.0 if passed else 40.0
    
    # We set fixable=True for all resolution/file size issues. 
    # The auto-corrector uses high-quality Lanczos interpolation to upscale, and saves as a compressed JPEG. 
    # If the upscaling makes the image too blurry, the blur_validator will catch it on the second pass anyway!
    fixable = True

    message = "Resolution and file size OK" if passed else ". ".join(issues)

    return CheckResult(
        check_name="resolution_check",
        passed=passed,
        score=score,
        fixable=fixable,
        message=message,
        details={
            "width": width,
            "height": height,
            "file_size_kb": round(file_size_kb, 2)
        }
    )
