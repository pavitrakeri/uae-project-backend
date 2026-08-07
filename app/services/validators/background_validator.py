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
    # Sample the TOP corners and a thin strip across the very top.
    # In portrait photos, clothing and shoulders often bleed into bottom corners
    # even at small margins. The top corners and top edge are always safe background.
    corner_y = max(int(img_h * 0.06), 4)  # top 6% height
    corner_x = max(int(img_w * 0.06), 4)  # side 6% width

    top_left   = img[:corner_y, :corner_x, :]
    top_right  = img[:corner_y, img_w - corner_x:, :]
    top_strip  = img[:corner_y, corner_x:img_w - corner_x, :]  # full top strip

    bg_pixels = np.concatenate(
        [top_left.reshape(-1, 3), top_right.reshape(-1, 3),
         top_strip.reshape(-1, 3)],
        axis=0
    )

    # Convert to grayscale values for brightness measurement
    bg_gray = 0.299 * bg_pixels[:, 2] + 0.587 * bg_pixels[:, 1] + 0.114 * bg_pixels[:, 0]

    # Filter out dark pixels (hair, clothing edges) — only measure actual background pixels.
    # Real background pixels in a UAE-compliant photo should be bright (>140).
    # This prevents hair/clothing bleeding into top corners from causing false failures.
    bright_mask = bg_gray > 140
    if bright_mask.sum() < len(bg_gray) * 0.3:
        # Less than 30% of sampled pixels are bright — background is genuinely non-white
        avg_brightness = float(np.mean(bg_gray))
        color_variance = float(np.var(bg_pixels.astype(np.float32)))
    else:
        # Measure only the bright/background pixels, ignoring hair/clothing
        bg_pixels_filtered = bg_pixels[bright_mask]
        avg_brightness = float(np.mean(bg_gray[bright_mask]))
        color_variance = float(np.var(bg_pixels_filtered.astype(np.float32)))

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
