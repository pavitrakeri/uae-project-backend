import cv2
from app.schemas import CheckResult
from app.config import settings

def check_blur(file_path: str) -> CheckResult:
    img = cv2.imread(file_path)
    if img is None:
        return CheckResult(
            check_name="blur_check",
            passed=False,
            score=0.0,
            fixable=False,
            message="Could not read image for blur analysis",
            details={}
        )

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    variance = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    passed = variance >= settings.BLUR_THRESHOLD
    score = float(min(100.0, (variance / settings.BLUR_THRESHOLD) * 100.0))
    score = round(score, 1)

    fixable = variance > (settings.BLUR_THRESHOLD * 0.5)

    message = "Image is clear" if passed else "Image is blurry"

    return CheckResult(
        check_name="blur_check",
        passed=passed,
        score=score,
        fixable=fixable,
        message=message,
        details={
            "laplacian_variance": round(variance, 2),
            "threshold": float(settings.BLUR_THRESHOLD)
        }
    )
