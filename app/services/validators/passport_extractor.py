import cv2
import re
import base64
import json
from typing import Dict, Any

from app.config import settings

try:
    import easyocr
    EASYOCR_AVAILABLE = True
except ImportError:
    EASYOCR_AVAILABLE = False

_extractor_reader = None

def get_extractor_reader():
    global _extractor_reader
    if _extractor_reader is None:
        # Load English and Arabic models
        _extractor_reader = easyocr.Reader(['en', 'ar'], gpu=False)
    return _extractor_reader

def _extract_with_openai(file_path: str) -> Dict[str, Any]:
    from openai import OpenAI
    
    with open(file_path, "rb") as f:
        image_data = base64.b64encode(f.read()).decode("utf-8")
        
    mime_type = "image/png" if file_path.lower().endswith(".png") else "image/jpeg"
    
    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    
    prompt = """You are a highly accurate data extraction API. 
Extract the following information from this passport image. 
Look for the Machine Readable Zone (MRZ) at the bottom or visual inspection fields.
Respond ONLY with a JSON object in this exact format:
{
    "mrz_found": true/false,
    "passport_number": "string or null",
    "name": "string (FIRSTNAME LASTNAME) or null",
    "arabic_name": "string (Name in Arabic script) or null",
    "dob": "string (YYMMDD or YYYY-MM-DD) or null",
    "nationality": "string (3 letter code or country name) or null"
}
Do not include markdown blocks, just raw JSON."""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        max_tokens=300,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{image_data}",
                            "detail": "high"
                        }
                    },
                    {
                        "type": "text",
                        "text": prompt
                    }
                ]
            }
        ]
    )
    
    raw_content = response.choices[0].message.content or "{}"
    if "```" in raw_content:
        raw_content = raw_content.split("```")[1]
        if raw_content.startswith("json"):
            raw_content = raw_content[4:]
            
    return json.loads(raw_content.strip())


def extract_passport_data(file_path: str) -> Dict[str, Any]:
    # 1. Try OpenAI if key is available
    if settings.OPENAI_API_KEY:
        try:
            data = _extract_with_openai(file_path)
            data["method"] = "openai"
            return data
        except Exception as e:
            print(f"OpenAI extraction failed, falling back to EasyOCR: {e}")
            
    # 2. Fallback to EasyOCR
    if not EASYOCR_AVAILABLE:
        return {"error": "EasyOCR not available, and OpenAI key missing/failed"}
        
    img = cv2.imread(file_path)
    if img is None:
        return {"error": "Could not read image"}

    # Scale down for OCR if needed
    h, w = img.shape[:2]
    max_dim = 1000
    if max(h, w) > max_dim:
        scale = max_dim / max(h, w)
        img = cv2.resize(img, (int(w * scale), int(h * scale)))

    rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    reader = get_extractor_reader()
    results = reader.readtext(rgb_img)
    
    mrz_lines = []
    
    for (bbox, text, prob) in results:
        # Clean text for MRZ detection
        clean_text = text.replace(" ", "").upper()
        # Look for MRZ patterns (P< or just long strings with <)
        if clean_text.startswith('P<') or (len(clean_text) > 20 and '<' in clean_text):
            mrz_lines.append(clean_text)

    data: Dict[str, Any] = {
        "mrz_found": False,
        "passport_number": None,
        "name": None,
        "dob": None,
        "nationality": None,
        "method": "easyocr_fallback"
    }

    if mrz_lines:
        data["mrz_found"] = True
        
        # Basic MRZ parsing
        name_match = re.search(r'P<([A-Z]{3})([A-Z<]+)', mrz_lines[0] if len(mrz_lines) > 0 else "")
        if name_match:
            data["nationality"] = name_match.group(1).replace('<', '')
            name_part = name_match.group(2)
            names = name_part.split('<<')
            if len(names) >= 2:
                last_name = names[0].replace('<', '')
                first_name = names[1].replace('<', ' ').strip()
                data["name"] = f"{first_name} {last_name}"
            else:
                data["name"] = names[0].replace('<', ' ')

        # Parse Passport number from line 2
        if len(mrz_lines) > 1:
            line2 = mrz_lines[1]
            if len(line2) >= 9:
                data["passport_number"] = line2[0:9].replace('<', '')
            if len(line2) >= 20:
                data["dob"] = line2[13:19]

    return data
