import os
import cv2
import numpy as np
from rembg import remove
from app.config import settings


def fix_background(image_bgr: np.ndarray) -> np.ndarray:
    """Removes the background and replaces it with pure white."""
    # rembg expects RGB or BGR depending on usage, but typically works best with raw bytes
    # or PIL images. We can pass a numpy array directly (BGR is fine, but RGB is safer).
    image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    
    # Remove background. Returns RGBA image with transparent background
    bg_removed_rgba = remove(image_rgb)
    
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
