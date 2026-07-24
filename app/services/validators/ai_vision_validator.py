"""
AI Vision Pre-Check using OpenAI GPT-4o Vision.

This validator catches issues that mathematical checks cannot detect:
- Hat or head covering (non-religious)
- Photo of a photo / photocopy
- Watermarks or logos
- Multiple people visible
- Face partially covered

This check is OPTIONAL. If the OPENAI_API_KEY is not set or the API is
unavailable, this validator is silently skipped and the pipeline continues
using only the mathematical validators.
"""

import base64
from app.schemas import CheckResult
from app.config import settings


SYSTEM_PROMPT = """You are a UAE visa photo compliance officer AI.
Your task is to inspect a submitted photo and identify issues that a computer vision system cannot easily detect mathematically.

Specifically, check for:
1. Is the person wearing a hat, cap, or non-religious head covering? (Hair, regardless of how it is styled, gelled, or slicked back, is NEVER a head covering. Do not mistake hair for a hat).
2. Does the photo appear to be a photocopy, a scan of a printed photo, or a photo taken of a screen/monitor?
3. Are there any visible watermarks, logos, text overlays, or photo studio branding on the image?
4. Is more than one person visible in the image?
5. Is the person's face partially obscured by hair across the eyes, a hand, or any object?
6. Is the person making an unnatural or exaggerated facial expression (e.g. very wide smile, grimace)?

Respond ONLY with a JSON object in this exact format:
{
  "passed": true or false,
  "issues": ["list of issue descriptions if any, or empty array if none"],
  "confidence": "high", "medium", or "low"
}

If the image passes all checks, set passed to true and issues to [].
Be strict but fair. Minor hair near the ears is acceptable. Standard clothing (like jacket collars, shirts, or ties) is perfectly acceptable and MUST NOT be flagged as head coverings or obscuring objects. Only flag clear violations like actual hats, hands covering the face, or sunglasses.
"""


def check_ai_vision(file_path: str) -> CheckResult:
    """
    Sends image to GPT-4o Vision for a holistic compliance pre-check.
    Falls back gracefully if OpenAI is unavailable.
    """
    api_key = getattr(settings, "OPENAI_API_KEY", "")
    if not api_key:
        return CheckResult(
            check_name="ai_vision_check",
            passed=True,
            score=100.0,
            fixable=False,
            message="AI Vision check skipped — OpenAI API key not configured",
            details={"skipped": True, "reason": "no_api_key"}
        )

    try:
        from openai import OpenAI
        import json

        # Read and base64-encode the image
        with open(file_path, "rb") as f:
            image_data = base64.b64encode(f.read()).decode("utf-8")

        # Detect the image mime type
        if file_path.lower().endswith(".png"):
            mime_type = "image/png"
        else:
            mime_type = "image/jpeg"

        client = OpenAI(api_key=api_key)

        response = client.chat.completions.create(
            model="gpt-4o-mini",  # Cost-efficient vision model
            max_tokens=300,
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{image_data}",
                                "detail": "low"  # 'low' is faster and cheaper for this use case
                            }
                        },
                        {
                            "type": "text",
                            "text": "Please inspect this UAE visa photo for compliance issues."
                        }
                    ]
                }
            ]
        )

        raw_content = response.choices[0].message.content or "{}"

        # Strip markdown code fences if GPT wraps in ```json ... ```
        if "```" in raw_content:
            raw_content = raw_content.split("```")[1]
            if raw_content.startswith("json"):
                raw_content = raw_content[4:]
        
        result_data = json.loads(raw_content.strip())

        passed = bool(result_data.get("passed", True))
        issues = result_data.get("issues", [])
        confidence = result_data.get("confidence", "medium")

        if passed:
            score = 100.0
            message = "AI Vision check passed — no policy violations detected"
        else:
            score = 0.0
            message = "; ".join(issues) if issues else "AI Vision detected a potential compliance issue"

        return CheckResult(
            check_name="ai_vision_check",
            passed=passed,
            score=score,
            fixable=False,  # AI vision issues require the user to retake the photo
            message=message,
            details={
                "issues": issues,
                "confidence": confidence,
                "model": "gpt-4o-mini"
            }
        )

    except Exception as e:
        # Any error (network, rate limit, invalid key) → skip gracefully
        return CheckResult(
            check_name="ai_vision_check",
            passed=True,
            score=100.0,
            fixable=False,
            message=f"AI Vision check skipped — service unavailable ({type(e).__name__})",
            details={"skipped": True, "reason": str(e)}
        )
