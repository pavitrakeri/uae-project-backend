import cv2
import numpy as np
from app.schemas import CheckResult
from app.config import settings

try:
    import easyocr
    EASYOCR_AVAILABLE = True
except ImportError:
    EASYOCR_AVAILABLE = False

_reader = None

def get_ocr_reader():
    global _reader
    if _reader is None:
        # Load English model. CPU only for compatibility.
        _reader = easyocr.Reader(['en'], gpu=False)
    return _reader

def check_ocr_readability(file_path: str) -> CheckResult:
    if not EASYOCR_AVAILABLE:
        return CheckResult(
            check_name="ocr_readability_check",
            passed=True,
            score=100.0,
            fixable=False,
            message="OCR check skipped (EasyOCR not available on this deployment tier)",
            details={"skipped": True}
        )
    """
    Checks if the image contains readable text. 
    If no text is found, it assumes the image is just a headshot and passes.
    If text is found, it evaluates the OCR confidence to ensure the document is not blurry.
    """
    img = cv2.imread(file_path)
    if img is None:
        return CheckResult(
            check_name="ocr_readability_check",
            passed=False,
            score=0.0,
            fixable=False,
            message="Could not read image for OCR",
            details={}
        )

    # Scale down image for faster OCR processing (max 800px on longest side)
    h, w = img.shape[:2]
    max_dim = 800
    if max(h, w) > max_dim:
        scale = max_dim / max(h, w)
        img = cv2.resize(img, (int(w * scale), int(h * scale)))

    # Convert to RGB as easyocr expects it
    rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    
    reader = get_ocr_reader()
    # Read text. Returns list of tuples: (bbox, text, prob)
    results = reader.readtext(rgb_img)
    
    total_chars = 0
    total_confidence = 0.0
    
    for (bbox, text, prob) in results:
        # Remove spaces to get actual character count
        clean_text = text.replace(" ", "")
        chars_len = len(clean_text)
        
        if chars_len > 0:
            total_chars += chars_len
            # Weight confidence by string length to avoid tiny artifacts skewing the average
            total_confidence += prob * chars_len
            
    if total_chars < settings.OCR_MIN_CHARS:
        return CheckResult(
            check_name="ocr_readability_check",
            passed=True,
            score=100.0,
            fixable=True,
            message="No significant text detected (assuming face-only photo)",
            details={
                "total_chars_detected": total_chars,
                "is_document": False
            }
        )
        
    avg_confidence = total_confidence / total_chars
    
    passed = avg_confidence >= settings.OCR_MIN_CONFIDENCE
    score = avg_confidence * 100.0
    
    if passed:
        message = f"Document text is readable (avg confidence: {avg_confidence:.2f})"
    else:
        message = f"Document text is blurry or unreadable (avg confidence: {avg_confidence:.2f}, minimum {settings.OCR_MIN_CONFIDENCE})"
        
    return CheckResult(
        check_name="ocr_readability_check",
        passed=bool(passed),
        score=float(score),
        fixable=False,  # Unfixable: cannot reliably de-blur text
        message=message,
        details={
            "total_chars_detected": total_chars,
            "avg_confidence": round(avg_confidence, 3),
            "is_document": True
        }
    )
