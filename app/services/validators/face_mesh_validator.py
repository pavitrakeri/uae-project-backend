import os
import math
import cv2
import numpy as np

os.environ['GLOG_minloglevel'] = '2'

try:
    import mediapipe as mp
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False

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

# Head pose reference landmarks
NOSE_TIP    = 4
CHIN        = 152
LEFT_EAR    = 234
RIGHT_EAR   = 454
LEFT_EYE_OUTER  = 33
RIGHT_EYE_OUTER = 263

MODEL_URL  = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"
MODEL_PATH = os.path.join(os.path.dirname(__file__), "face_landmarker.task")


def _download_model_if_needed():
    if not os.path.exists(MODEL_PATH):
        import requests
        print("Downloading MediaPipe face landmarker model (first run only)...")
        r = requests.get(MODEL_URL)
        r.raise_for_status()
        with open(MODEL_PATH, "wb") as f:
            f.write(r.content)


def _get_landmarker():
    _download_model_if_needed()
    base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
    options = vision.FaceLandmarkerOptions(
        base_options=base_options,
        output_face_blendshapes=False,
        output_facial_transformation_matrixes=True,
        num_faces=1,
        min_face_detection_confidence=settings.FACE_MESH_CONFIDENCE,
        min_face_presence_confidence=settings.FACE_MESH_CONFIDENCE,
    )
    return vision.FaceLandmarker.create_from_options(options)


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
    if not MEDIAPIPE_AVAILABLE:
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

    img_h, img_w = img.shape[:2]
    rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_img)

    try:
        with _get_landmarker() as landmarker:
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
    if not head_straight:
        if yaw_deg > settings.HEAD_YAW_MAX_DEG:
            issues.append(
                f"Face is turned sideways (yaw {yaw_deg:.1f}°, maximum {settings.HEAD_YAW_MAX_DEG:.0f}°)"
            )
        if roll_deg > settings.HEAD_TILT_MAX_DEG:
            issues.append(
                f"Head is tilted (tilt {roll_deg:.1f}°, maximum {settings.HEAD_TILT_MAX_DEG:.0f}°)"
            )

    passed = eyes_open and head_straight

    if passed:
        score = 100.0
        message = "Eyes open and head position is straight"
    else:
        score = 40.0
        if eyes_open:    score += 30.0
        if head_straight: score += 30.0
        message = "; ".join(issues)

    # Eyes closed = not reliably fixable; pose is fixable (ask user to retake)
    fixable = head_straight or (not eyes_open and head_straight)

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
            "yaw_deg": round(yaw_deg, 2),
            "roll_deg": round(roll_deg, 2),
            "head_straight": bool(head_straight)
        }
    )
