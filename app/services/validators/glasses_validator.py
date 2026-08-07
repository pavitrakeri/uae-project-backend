import os
import cv2
import numpy as np

os.environ['GLOG_minloglevel'] = '2'

# We lazy-load mediapipe inside the landmarker initialization to save memory on startup.

from app.schemas import CheckResult
from app.config import settings

# Face landmarker model (shared with face_mesh_validator)
MODEL_URL  = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"
MODEL_PATH = os.path.join(os.path.dirname(__file__), "face_landmarker.task")

# MediaPipe eye-region landmark indices
# We use the outer bounding landmarks of each eye to crop the eye region
LEFT_EYE_LANDMARKS  = [33, 160, 158, 133, 153, 144]   # left eye contour
RIGHT_EYE_LANDMARKS = [362, 385, 387, 263, 373, 380]  # right eye contour


def _download_model_if_needed():
    if not os.path.exists(MODEL_PATH):
        import requests
        print("Downloading MediaPipe face landmarker model (first run only)...")
        r = requests.get(MODEL_URL)
        r.raise_for_status()
        with open(MODEL_PATH, "wb") as f:
            f.write(r.content)


def _get_landmarker():
    try:
        import requests
        from mediapipe.tasks import python
        from mediapipe.tasks.python import vision
    except ImportError:
        return None
        
    _download_model_if_needed()
    base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
    options = vision.FaceLandmarkerOptions(
        base_options=base_options,
        output_face_blendshapes=False,
        output_facial_transformation_matrixes=False,
        num_faces=1,
        min_face_detection_confidence=settings.FACE_MESH_CONFIDENCE,
        min_face_presence_confidence=settings.FACE_MESH_CONFIDENCE,
    )
    return vision.FaceLandmarker.create_from_options(options)


def _get_eye_region_bbox(landmarks, eye_indices, img_w, img_h, padding: float = 0.5):
    """Return (x1, y1, x2, y2) pixel bounding box for a set of eye landmarks with padding."""
    xs = [landmarks[i].x * img_w for i in eye_indices]
    ys = [landmarks[i].y * img_h for i in eye_indices]

    eye_w = max(xs) - min(xs)
    eye_h = max(ys) - min(ys)

    x1 = int(max(0, min(xs) - eye_w * padding))
    x2 = int(min(img_w, max(xs) + eye_w * padding))
    y1 = int(max(0, min(ys) - eye_h * padding * 2))
    y2 = int(min(img_h, max(ys) + eye_h * padding * 2))

    return x1, y1, x2, y2


def _eye_region_metrics(gray_img, bbox):
    """Return (edge_ratio, avg_brightness) for the eye region."""
    x1, y1, x2, y2 = bbox
    if x2 <= x1 or y2 <= y1:
        return 0.0, 255.0

    region = gray_img[y1:y2, x1:x2]
    if region.size == 0:
        return 0.0, 255.0

    edges = cv2.Canny(region,
                      threshold1=settings.GLASSES_EDGE_THRESHOLD,
                      threshold2=settings.GLASSES_EDGE_THRESHOLD * 3)
    edge_ratio = float(np.count_nonzero(edges)) / region.size
    avg_brightness = float(np.mean(region))
    return edge_ratio, avg_brightness


def check_glasses(file_path: str) -> CheckResult:
    # _get_landmarker returns None if mediapipe is not installed
    # but we wait until we actually need it inside the try block below to get the object,
    # so we just skip the MEDIAPIPE_AVAILABLE check here and handle it gracefully below.
    img = cv2.imread(file_path)
    if img is None:
        return CheckResult(
            check_name="glasses_check",
            passed=False,
            score=0.0,
            fixable=False,
            message="Could not read image for glasses analysis",
            details={}
        )

    try:
        import mediapipe as mp
        landmarker = _get_landmarker()
        if landmarker is None:
            return CheckResult(
                check_name="glasses_check",
                passed=True,
                score=100.0,
                fixable=False,
                message="Glasses check skipped (AI model not available on this deployment tier)",
                details={"skipped": True}
            )
            
        img_h, img_w = img.shape[:2]
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_img)
        with landmarker:
            result = landmarker.detect(mp_image)
    except Exception as e:
        return CheckResult(
            check_name="glasses_check",
            passed=False,
            score=0.0,
            fixable=False,
            message="Error during glasses analysis — ensure the image contains a clear face",
            details={"error": str(e)}
        )

    if not result.face_landmarks:
        return CheckResult(
            check_name="glasses_check",
            passed=False,
            score=0.0,
            fixable=False,
            message="No face detected — cannot perform glasses check",
            details={}
        )

    landmarks = result.face_landmarks[0]

    left_bbox  = _get_eye_region_bbox(landmarks, LEFT_EYE_LANDMARKS,  img_w, img_h)
    right_bbox = _get_eye_region_bbox(landmarks, RIGHT_EYE_LANDMARKS, img_w, img_h)

    left_edge_ratio, left_brightness = _eye_region_metrics(gray, left_bbox)
    right_edge_ratio, right_brightness = _eye_region_metrics(gray, right_bbox)
    
    avg_edge_ratio = (left_edge_ratio + right_edge_ratio) / 2.0
    avg_brightness = (left_brightness + right_brightness) / 2.0

    heavy_frames = avg_edge_ratio > settings.GLASSES_EDGE_RATIO_MAX
    dark_lenses = avg_brightness < settings.GLASSES_MIN_BRIGHTNESS
    
    glasses_detected = heavy_frames or dark_lenses

    if not glasses_detected:
        return CheckResult(
            check_name="glasses_check",
            passed=True,
            score=100.0,
            fixable=True,
            message="No glasses detected — eye region is clear",
            details={
                "left_eye_edge_ratio": round(left_edge_ratio, 3),
                "right_eye_edge_ratio": round(right_edge_ratio, 3),
                "avg_edge_ratio": round(avg_edge_ratio, 3),
                "edge_threshold": settings.GLASSES_EDGE_RATIO_MAX,
                "avg_brightness": round(avg_brightness, 1),
                "brightness_threshold": settings.GLASSES_MIN_BRIGHTNESS,
                "heavy_frames_detected": heavy_frames,
                "dark_lenses_detected": dark_lenses
            }
        )
    else:
        return CheckResult(
            check_name="glasses_check",
            passed=False,
            score=0.0,
            # Glasses can be removed — user should retake the photo
            fixable=True,
            message=(
                f"Heavy frames, tinted lenses, or glare detected (edge ratio {avg_edge_ratio:.3f}, "
                f"maximum {settings.GLASSES_EDGE_RATIO_MAX:.2f}) — "
                "glasses are only permitted if frames are thin and eyes are clearly visible"
            ),
            details={
                "left_eye_edge_ratio": round(left_edge_ratio, 3),
                "right_eye_edge_ratio": round(right_edge_ratio, 3),
                "avg_edge_ratio": round(avg_edge_ratio, 3),
                "edge_threshold": settings.GLASSES_EDGE_RATIO_MAX,
                "avg_brightness": round(avg_brightness, 1),
                "brightness_threshold": settings.GLASSES_MIN_BRIGHTNESS,
                "heavy_frames_detected": heavy_frames,
                "dark_lenses_detected": dark_lenses
            }
        )
