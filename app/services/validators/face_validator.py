import os
import cv2
from app.schemas import CheckResult
from app.config import settings

# Suppress MediaPipe logs
os.environ['GLOG_minloglevel'] = '2'

# We lazy-load mediapipe inside the detector initialization to save memory on startup.

MODEL_URL = 'https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite'
MODEL_PATH = os.path.join(os.path.dirname(__file__), 'blaze_face_short_range.tflite')

_face_detector = None

def get_face_detector():
    global _face_detector
    if _face_detector is not None:
        return _face_detector
        
    try:
        import requests
        from mediapipe.tasks import python
        from mediapipe.tasks.python import vision
    except ImportError:
        return None
        
    if not os.path.exists(MODEL_PATH):
        print("Downloading MediaPipe face detection model (first run only)...")
        r = requests.get(MODEL_URL)
        r.raise_for_status()
        with open(MODEL_PATH, 'wb') as f:
            f.write(r.content)
            
    base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
    options = vision.FaceDetectorOptions(
        base_options=base_options,
        min_detection_confidence=settings.FACE_DETECTION_CONFIDENCE
    )
    _face_detector = vision.FaceDetector.create_from_options(options)
    return _face_detector

def check_face(file_path: str) -> CheckResult:
    detector = get_face_detector()
    if detector is None:
        return CheckResult(
            check_name="face_check",
            passed=True,
            score=100.0,
            fixable=False,
            message="Face check skipped (AI model not available on this deployment tier)",
            details={"skipped": True}
        )
    img = cv2.imread(file_path)
    if img is None:
        return CheckResult(
            check_name="face_check",
            passed=False,
            score=0.0,
            fixable=False,
            message="Could not read image for face analysis",
            details={}
        )

    try:
        import mediapipe as mp
        rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_img)
        detection_result = detector.detect(mp_image)
    except Exception as e:
        return CheckResult(
            check_name="face_check",
            passed=False,
            score=0.0,
            fixable=False,
            message="Error analyzing face",
            details={"error": str(e)}
        )

    detections = detection_result.detections if detection_result.detections else []
    face_count = len(detections)

    if face_count == 0:
        return CheckResult(
            check_name="face_check",
            passed=False,
            score=0.0,
            fixable=False,
            message="No face detected in the image",
            details={"face_count": 0}
        )

    if face_count > 1:
        return CheckResult(
            check_name="face_check",
            passed=False,
            score=0.0,
            fixable=False,
            message="Multiple faces detected — photo must contain exactly one person",
            details={"face_count": face_count}
        )

    # Exactly one face
    detection = detections[0]
    bbox = detection.bounding_box
    confidence = float(detection.categories[0].score) if detection.categories else 0.0

    img_h, img_w = img.shape[:2]

    # Convert absolute pixels to relative ratios
    face_height_ratio = float(bbox.height) / img_h
    center_x = (float(bbox.origin_x) + float(bbox.width) / 2.0) / img_w
    center_y = (float(bbox.origin_y) + float(bbox.height) / 2.0) / img_h

    size_ok = (settings.FACE_HEIGHT_RATIO_MIN <= face_height_ratio <= settings.FACE_HEIGHT_RATIO_MAX)
    centered_x = (settings.FACE_CENTER_X_MIN <= center_x <= settings.FACE_CENTER_X_MAX)
    centered_y = (settings.FACE_CENTER_Y_MIN <= center_y <= settings.FACE_CENTER_Y_MAX)

    issues = []
    if not size_ok:
        issues.append(f"Face size is out of bounds (ratio {face_height_ratio:.3f}, expected {settings.FACE_HEIGHT_RATIO_MIN:.2f}–{settings.FACE_HEIGHT_RATIO_MAX:.2f})")
    if not centered_x:
        issues.append(f"Face not horizontally centered (center_x {center_x:.3f}, expected {settings.FACE_CENTER_X_MIN:.2f}–{settings.FACE_CENTER_X_MAX:.2f})")
    if not centered_y:
        issues.append(f"Face not vertically centered (center_y {center_y:.3f}, expected {settings.FACE_CENTER_Y_MIN:.2f}–{settings.FACE_CENTER_Y_MAX:.2f})")

    passed = (size_ok and centered_x and centered_y)
    
    if passed:
        score = 100.0
        message = "Face detected with correct position and size"
    else:
        score = 40.0
        if size_ok: score += 20.0
        if centered_x: score += 20.0
        if centered_y: score += 20.0
        message = "; ".join(issues)

    fixable = True if not passed else True

    details = {
        "face_count": face_count,
        "face_height_ratio": round(face_height_ratio, 3),
        "center_x": round(center_x, 3),
        "center_y": round(center_y, 3),
        "detection_confidence": round(confidence, 3),
        "size_ok": bool(size_ok),
        "centered_x": bool(centered_x),
        "centered_y": bool(centered_y)
    }

    return CheckResult(
        check_name="face_check",
        passed=passed,
        score=score,
        fixable=fixable,
        message=message,
        details=details
    )
