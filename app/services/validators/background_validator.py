import cv2
import numpy as np
from app.schemas import CheckResult
from app.config import settings


def check_background(file_path: str) -> CheckResult:
    img = cv2.imread(file_path)
    if img is None:
        return CheckResult(
            check_name="background_check",
            passed=False,
            score=0.0,
            fixable=False,
            message="Could not read image for background analysis",
            details={}
        )

    img_h, img_w = img.shape[:2]
    margin_y = int(img_h * settings.BG_SAMPLE_MARGIN)
    margin_x = int(img_w * settings.BG_SAMPLE_MARGIN)

    # Sample only the FOUR CORNERS of the image.
    # In any portrait photo the corners are guaranteed to be pure background —
    # hair, face, shoulders and clothing never reach the very corners.
    # This avoids false positives from clothing appearing along the bottom edge.
    top_left     = img[:margin_y, :margin_x, :]
    top_right    = img[:margin_y, img_w - margin_x:, :]
    bottom_left  = img[img_h - margin_y:, :margin_x, :]
    bottom_right = img[img_h - margin_y:, img_w - margin_x:, :]

    bg_pixels = np.concatenate(
        [top_left.reshape(-1, 3), top_right.reshape(-1, 3),
         bottom_left.reshape(-1, 3), bottom_right.reshape(-1, 3)],
        axis=0
    )

    # Convert to grayscale values for brightness measurement
    bg_gray = 0.299 * bg_pixels[:, 2] + 0.587 * bg_pixels[:, 1] + 0.114 * bg_pixels[:, 0]

    avg_brightness = float(np.mean(bg_gray))
    color_variance = float(np.var(bg_pixels.astype(np.float32)))

    brightness_ok = avg_brightness >= settings.BG_MIN_BRIGHTNESS
    uniformity_ok = color_variance <= settings.BG_MAX_COLOR_VARIANCE

    issues = []
    if not brightness_ok:
        issues.append(
            f"Background too dark (brightness {avg_brightness:.1f}, "
            f"minimum {settings.BG_MIN_BRIGHTNESS:.0f}) — UAE visa requires a plain white background"
        )
    if not uniformity_ok:
        issues.append(
            f"Background is not uniform (variance {color_variance:.1f}, "
            f"maximum {settings.BG_MAX_COLOR_VARIANCE:.0f}) — remove patterns or busy backgrounds"
        )

    passed = brightness_ok and uniformity_ok

    if passed:
        score = 100.0
        message = "Background is plain and bright — meets UAE visa standards"
    else:
        # Each failing sub-check deducts 50 points
        score = 100.0 - (50.0 * (not brightness_ok)) - (50.0 * (not uniformity_ok))
        message = "; ".join(issues)

    # Background removal/replacement is a well-understood fixable operation
    fixable = True

    return CheckResult(
        check_name="background_check",
        passed=passed,
        score=round(score, 1),
        fixable=fixable,
        message=message,
        details={
            "avg_brightness": round(avg_brightness, 2),
            "color_variance": round(color_variance, 2),
            "brightness_ok": bool(brightness_ok),
            "uniformity_ok": bool(uniformity_ok),
            "sample_margin_pct": settings.BG_SAMPLE_MARGIN * 100
        }
    )
