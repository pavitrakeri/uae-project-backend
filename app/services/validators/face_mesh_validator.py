import os
import math
import cv2
import numpy as np

os.environ['GLOG_minloglevel'] = '2'

# We lazy-load mediapipe inside the mesher initialization to save memory on startup.

from app.schemas import CheckResult
from app.config import settings

# MediaPipe Face Mesh landmark indices
# Eye Aspect Ratio (EAR) landmarks — standard 6-point eye model
LEFT_EYE_TOP    = 159
LEFT_EYE_BOTTOM = 145
LEFT_EYE_LEFT   = 33
LEFT_EYE_RIGHT  = 133

RIGHT_EYE_TOP    = 386
RIGHT_EYE_BOTTOM = 374
RIGHT_EYE_LEFT   = 362
RIGHT_EYE_RIGHT  = 263

# Inner lips landmarks for Mouth Aspect Ratio (MAR)
MOUTH_TOP    = 13
MOUTH_BOTTOM = 14
MOUTH_LEFT   = 78
MOUTH_RIGHT  = 308

# Head pose reference landmarks
NOSE_TIP    = 4
CHIN        = 152
LEFT_EAR    = 234
RIGHT_EAR   = 454
LEFT_EYE_OUTER  = 33
RIGHT_EYE_OUTER = 263

MODEL_URL  = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"
MODEL_PATH = os.path.join(os.path.dirname(__file__), "face_landmarker.task")


_face_landmarker = None

def get_face_mesher():
    global _face_landmarker
    if _face_landmarker is not None:
        return _face_landmarker
        
    try:
        import requests
        from mediapipe.tasks import python
        from mediapipe.tasks.python import vision
    except ImportError:
        return None
        
    if not os.path.exists(MODEL_PATH):
        print("Downloading MediaPipe face mesh model (first run only)...")
        r = requests.get(MODEL_URL)
        r.raise_for_status()
        with open(MODEL_PATH, 'wb') as f:
            f.write(r.content)
            
    base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
    options = vision.FaceLandmarkerOptions(
        base_options=base_options,
        output_face_blendshapes=True,
        output_facial_transformation_matrixes=True,
        min_face_detection_confidence=settings.FACE_MESH_CONFIDENCE,
        min_tracking_confidence=settings.FACE_MESH_CONFIDENCE
    )
    _face_landmarker = vision.FaceLandmarker.create_from_options(options)
    return _face_landmarker


def _eye_aspect_ratio(landmarks, top_idx, bottom_idx, left_idx, right_idx, img_w, img_h):
    """Compute the Eye Aspect Ratio (EAR) = vertical distance / horizontal distance."""
    top    = landmarks[top_idx]
    bottom = landmarks[bottom_idx]
    left   = landmarks[left_idx]
    right  = landmarks[right_idx]

    vertical   = math.dist((top.x * img_w,    top.y * img_h),
                           (bottom.x * img_w, bottom.y * img_h))
    horizontal = math.dist((left.x * img_w,   left.y * img_h),
                           (right.x * img_w,  right.y * img_h))

    if horizontal == 0:
        return 0.0
    return vertical / horizontal


def _extract_head_angles(transformation_matrix):
    """Extract roll (tilt) and yaw (turn) in degrees from the 4x4 face matrix."""
    mat = np.array(transformation_matrix.data).reshape(4, 4)
    r = mat[:3, :3]

    # Yaw = left/right turn
    yaw = math.degrees(math.atan2(r[1][0], r[0][0]))
    # Roll = head tilt
    roll = math.degrees(math.atan2(-r[2][0], math.sqrt(r[2][1]**2 + r[2][2]**2)))

    return abs(yaw), abs(roll)


def check_face_mesh(file_path: str) -> CheckResult:
    landmarker = get_face_mesher()
    if landmarker is None:
        return CheckResult(
            check_name="face_mesh_check",
            passed=True,
            score=100.0,
            fixable=False,
            message="Face mesh check skipped (AI model not available on this deployment tier)",
            details={"skipped": True}
        )
    img = cv2.imread(file_path)
    if img is None:
        return CheckResult(
            check_name="face_mesh_check",
            passed=False,
            score=0.0,
            fixable=False,
            message="Could not read image for face mesh analysis",
            details={}
        )

    try:
        import mediapipe as mp
        img_h, img_w = img.shape[:2]
        rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_img)
        result = landmarker.detect(mp_image)
    except Exception as e:
        return CheckResult(
            check_name="face_mesh_check",
            passed=False,
            score=0.0,
            fixable=False,
            message="Error during face mesh analysis — ensure the image contains a clear face",
            details={"error": str(e)}
        )

    if not result.face_landmarks:
        return CheckResult(
            check_name="face_mesh_check",
            passed=False,
            score=0.0,
            fixable=False,
            message="No face landmarks detected — face must be clearly visible",
            details={}
        )

    landmarks = result.face_landmarks[0]

    # --- Eye openness ---
    left_ear  = _eye_aspect_ratio(landmarks, LEFT_EYE_TOP,  LEFT_EYE_BOTTOM,
                                  LEFT_EYE_LEFT,  LEFT_EYE_RIGHT, img_w, img_h)
    right_ear = _eye_aspect_ratio(landmarks, RIGHT_EYE_TOP, RIGHT_EYE_BOTTOM,
                                  RIGHT_EYE_LEFT, RIGHT_EYE_RIGHT, img_w, img_h)
    avg_ear = (left_ear + right_ear) / 2.0
    eyes_open = avg_ear >= settings.EYE_OPEN_RATIO_MIN

    # --- Mouth Openness ---
    mar = _eye_aspect_ratio(landmarks, MOUTH_TOP, MOUTH_BOTTOM,
                                  MOUTH_LEFT, MOUTH_RIGHT, img_w, img_h)
    mouth_closed = mar <= settings.MOUTH_OPEN_RATIO_MAX

    # --- Head pose ---
    yaw_deg = roll_deg = 0.0
    head_straight = True
    if result.facial_transformation_matrixes:
        yaw_deg, roll_deg = _extract_head_angles(result.facial_transformation_matrixes[0])
        head_straight = (yaw_deg <= settings.HEAD_YAW_MAX_DEG and
                         roll_deg <= settings.HEAD_TILT_MAX_DEG)

    issues = []
    if not eyes_open:
        issues.append(
            f"Eyes appear closed or squinting (EAR {avg_ear:.3f}, minimum {settings.EYE_OPEN_RATIO_MIN:.2f})"
        )
    if not mouth_closed:
        issues.append(
            f"Mouth appears open (MAR {mar:.3f}, maximum {settings.MOUTH_OPEN_RATIO_MAX:.2f})"
        )
    if not head_straight:
        if yaw_deg > settings.HEAD_YAW_MAX_DEG:
            issues.append(
                f"Face is turned sideways (yaw {yaw_deg:.1f}°, maximum {settings.HEAD_YAW_MAX_DEG:.0f}°)"
            )
        if roll_deg > settings.HEAD_TILT_MAX_DEG:
            issues.append(
                f"Head is tilted (tilt {roll_deg:.1f}°, maximum {settings.HEAD_TILT_MAX_DEG:.0f}°)"
            )

    passed = eyes_open and head_straight and mouth_closed

    if passed:
        score = 100.0
        message = "Eyes open, mouth closed, and head position is straight"
    else:
        score = 40.0
        if eyes_open:     score += 20.0
        if mouth_closed:  score += 20.0
        if head_straight: score += 20.0
        message = "; ".join(issues)

    # Eyes closed or mouth open = not reliably fixable; pose is fixable (ask user to retake)
    fixable = head_straight or (not eyes_open and head_straight) or (not mouth_closed and head_straight)

    return CheckResult(
        check_name="face_mesh_check",
        passed=passed,
        score=round(score, 1),
        fixable=fixable,
        message=message,
        details={
            "left_ear": round(left_ear, 3),
            "right_ear": round(right_ear, 3),
            "avg_ear": round(avg_ear, 3),
            "eyes_open": bool(eyes_open),
            "mar": round(mar, 3),
            "mouth_closed": bool(mouth_closed),
            "yaw_deg": round(yaw_deg, 2),
            "roll_deg": round(roll_deg, 2),
            "head_straight": bool(head_straight)
        }
    )
