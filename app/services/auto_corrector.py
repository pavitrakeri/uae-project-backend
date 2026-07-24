import os
import cv2
import numpy as np
from app.config import settings

try:
    from rembg import remove
    REMBG_AVAILABLE = True
except ImportError:
    REMBG_AVAILABLE = False

try:
    import mediapipe as mp
    from app.services.validators.face_validator import get_face_detector
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False

_rembg_session = None

def get_rembg_session():
    global _rembg_session
    if _rembg_session is None:
        from rembg import new_session
        _rembg_session = new_session()
    return _rembg_session

def fix_background(image_bgr: np.ndarray) -> np.ndarray:
    """Removes the background and replaces it with pure white."""
    if not REMBG_AVAILABLE:
        return image_bgr
    # rembg expects RGB or BGR depending on usage, but typically works best with raw bytes
    # or PIL images. We can pass a numpy array directly (BGR is fine, but RGB is safer).
    image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    
    # Remove background. Returns RGBA image with transparent background
    bg_removed_rgba = remove(image_rgb, session=get_rembg_session())
    
    # Composite over a pure white background
    white_bg = np.ones_like(bg_removed_rgba, dtype=np.uint8) * 255
    
    # Alpha compositing
    alpha = bg_removed_rgba[:, :, 3] / 255.0
    for c in range(3):
        white_bg[:, :, c] = (alpha * bg_removed_rgba[:, :, c] +
                             (1 - alpha) * white_bg[:, :, c])
                             
    # Convert back to BGR for OpenCV saving
    final_bgr = cv2.cvtColor(white_bg[:, :, :3], cv2.COLOR_RGB2BGR)
    return final_bgr


def fix_brightness_contrast(image_bgr: np.ndarray) -> np.ndarray:
    """Uses CLAHE (Contrast Limited Adaptive Histogram Equalization) on the L channel of LAB color space."""
    # Convert to LAB color space
    lab = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2LAB)
    l_channel, a, b = cv2.split(lab)
    
    # Apply CLAHE to L channel
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    cl = clahe.apply(l_channel)
    
    # Merge the CLAHE enhanced L channel with the original A and B channels
    merged_lab = cv2.merge((cl, a, b))
    
    # Convert back to BGR
    final_bgr = cv2.cvtColor(merged_lab, cv2.COLOR_LAB2BGR)
    return final_bgr


def fix_face_position(image_bgr: np.ndarray) -> np.ndarray:
    """Calculates ideal crop bounds to perfectly center and size the face, padding with white if needed."""
    if not MEDIAPIPE_AVAILABLE:
        return image_bgr
    try:
        img_h, img_w = image_bgr.shape[:2]
        rgb_img = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_img)
        detector = get_face_detector()
        detection_result = detector.detect(mp_image)
        detections = detection_result.detections if detection_result.detections else []
    except Exception:
        return image_bgr
    if len(detections) != 1:
        # If no face or multiple faces, we cannot safely auto-crop
        return image_bgr

    bbox = detections[0].bounding_box
    face_pixel_height = bbox.height
    face_center_x = bbox.origin_x + bbox.width / 2.0
    face_center_y = bbox.origin_y + bbox.height / 2.0

    # Calculate target image size to make the face height exactly TARGET_FACE_RATIO
    target_img_height = face_pixel_height / settings.TARGET_FACE_RATIO
    target_img_width = target_img_height  # We want a square image

    # Calculate where the top-left corner of the crop should be in the original image
    crop_x1 = face_center_x - (settings.TARGET_FACE_CENTER_X * target_img_width)
    crop_y1 = face_center_y - (settings.TARGET_FACE_CENTER_Y * target_img_height)
    crop_x2 = crop_x1 + target_img_width
    crop_y2 = crop_y1 + target_img_height

    # Create a white canvas of the target size
    canvas_h, canvas_w = int(target_img_height), int(target_img_width)
    if canvas_h <= 0 or canvas_w <= 0:
        return image_bgr
        
    canvas = np.ones((canvas_h, canvas_w, 3), dtype=np.uint8) * 255

    # Calculate the intersection between the crop box and the original image
    src_x1 = max(0, int(crop_x1))
    src_y1 = max(0, int(crop_y1))
    src_x2 = min(img_w, int(crop_x2))
    src_y2 = min(img_h, int(crop_y2))

    # Calculate where this intersection goes on the new canvas
    dst_x1 = src_x1 - int(crop_x1)
    dst_y1 = src_y1 - int(crop_y1)
    
    paste_w = src_x2 - src_x1
    paste_h = src_y2 - src_y1
    
    # Fix float rounding off-by-one errors that might push dst_x2/dst_y2 slightly past canvas bounds
    if dst_x1 + paste_w > canvas_w:
        paste_w = canvas_w - dst_x1
        src_x2 = src_x1 + paste_w
    if dst_y1 + paste_h > canvas_h:
        paste_h = canvas_h - dst_y1
        src_y2 = src_y1 + paste_h
        
    dst_x2 = dst_x1 + paste_w
    dst_y2 = dst_y1 + paste_h

    # Paste the original image onto the white canvas
    if dst_x2 > dst_x1 and dst_y2 > dst_y1:
        canvas[dst_y1:dst_y2, dst_x1:dst_x2] = image_bgr[src_y1:src_y2, src_x1:src_x2]

    # Resize to the final standard output resolution
    final_size = (settings.TARGET_RESOLUTION, settings.TARGET_RESOLUTION)
    final_img = cv2.resize(canvas, final_size, interpolation=cv2.INTER_LANCZOS4)
    
    return final_img


def auto_correct_image(file_path: str, failed_checks: list[str]) -> str:
    """
    Applies necessary corrections based on which checks failed.
    Returns the file path to the corrected image.
    """
    img = cv2.imread(file_path)
    if img is None:
        return file_path
        
    corrected = False
    
    if "background_check" in failed_checks:
        img = fix_background(img)
        corrected = True

    if "face_check" in failed_checks or "resolution_check" in failed_checks:
        img = fix_face_position(img)
        corrected = True
        
    if "brightness_check" in failed_checks:
        img = fix_brightness_contrast(img)
        corrected = True
        
    if corrected:
        # Create a new filename for the corrected image
        base, ext = os.path.splitext(file_path)
        # Force JPG for standardization if we did any processing
        new_path = f"{base}_corrected.jpg"
        cv2.imwrite(new_path, img)
        return new_path
        
    return file_path
