import cv2
import numpy as np
from app.schemas import CheckResult
from app.config import settings


def check_brightness(file_path: str) -> CheckResult:
    img = cv2.imread(file_path)
    if img is None:
        return CheckResult(
            check_name="brightness_check",
            passed=False,
            score=0.0,
            fixable=False,
            message="Could not read image for brightness analysis",
            details={}
        )

    # Convert to grayscale for per-pixel brightness analysis
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    avg_brightness = float(np.mean(gray))
    contrast = float(np.std(gray))  # std dev = how much pixel values vary = contrast

    too_dark      = avg_brightness < settings.BRIGHTNESS_MIN
    overexposed   = avg_brightness > settings.BRIGHTNESS_MAX
    low_contrast  = contrast < settings.CONTRAST_MIN

    issues = []
    if too_dark:
        issues.append(
            f"Image is too dark (brightness {avg_brightness:.1f}, "
            f"minimum {settings.BRIGHTNESS_MIN:.0f}) — improve lighting"
        )
    if overexposed:
        issues.append(
            f"Image is overexposed (brightness {avg_brightness:.1f}, "
            f"maximum {settings.BRIGHTNESS_MAX:.0f}) — reduce lighting or exposure"
        )
    if low_contrast:
        issues.append(
            f"Image has poor contrast (std dev {contrast:.1f}, "
            f"minimum {settings.CONTRAST_MIN:.0f}) — image appears flat or washed out"
        )

    passed = not (too_dark or overexposed or low_contrast)

    if passed:
        score = 100.0
        message = "Brightness and contrast are within acceptable range"
    else:
        # Each failing sub-check deducts proportional points
        sub_checks = [too_dark, overexposed, low_contrast]
        failed_count = sum(sub_checks)
        score = max(0.0, 100.0 - (failed_count * 33.3))
        message = "; ".join(issues)

    # Brightness/contrast issues are fixable via image processing (gamma, CLAHE, etc.)
    fixable = not (too_dark and low_contrast)  # severely dark + flat = unreliable to fix

    return CheckResult(
        check_name="brightness_check",
        passed=passed,
        score=round(score, 1),
        fixable=fixable,
        message=message,
        details={
            "avg_brightness": round(avg_brightness, 2),
            "contrast_std_dev": round(contrast, 2),
            "brightness_ok": bool(not too_dark and not overexposed),
            "contrast_ok": bool(not low_contrast),
            "brightness_min": settings.BRIGHTNESS_MIN,
            "brightness_max": settings.BRIGHTNESS_MAX,
            "contrast_min": settings.CONTRAST_MIN
        }
    )
