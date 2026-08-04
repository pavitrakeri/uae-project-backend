from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    APP_NAME: str = "UAE Visa Image Validator"
    UPLOAD_DIR: str = "uploads"
    DATABASE_URL: str = "sqlite:///./visa_validator.db"
    MIN_WIDTH: int = 600
    MIN_HEIGHT: int = 600
    MAX_FILE_SIZE_MB: float = 1.0
    MIN_FILE_SIZE_KB: float = 5.0
    ALLOWED_FORMATS: list[str] = ["JPEG", "JPG", "PNG"]
    BLUR_THRESHOLD: float = 100.0
    FACE_DETECTION_CONFIDENCE: float = 0.6
    FACE_HEIGHT_RATIO_MIN: float = 0.40
    FACE_HEIGHT_RATIO_MAX: float = 0.55
    FACE_CENTER_X_MIN: float = 0.35
    FACE_CENTER_X_MAX: float = 0.65
    FACE_CENTER_Y_MIN: float = 0.25
    FACE_CENTER_Y_MAX: float = 0.65

    # Background validation thresholds (UAE visa requires plain white/off-white background)
    BG_MIN_BRIGHTNESS: float = 150.0     # 0-255; relaxed to account for real lighting/shadows
    BG_MAX_COLOR_VARIANCE: float = 5000.0 # relaxed to tolerate clothes near edges & JPEG artifacts
    BG_SAMPLE_MARGIN: float = 0.05        # fraction of image edges to sample for background

    # Brightness & contrast thresholds
    BRIGHTNESS_MIN: float = 80.0    # avg pixel brightness; below = too dark
    BRIGHTNESS_MAX: float = 220.0   # avg pixel brightness; above = overexposed/washed out
    CONTRAST_MIN: float = 40.0      # std dev of pixel values; below = flat/low contrast

    # Face Mesh — eye openness & head pose thresholds
    EYE_OPEN_RATIO_MIN: float = 0.20   # eye aspect ratio (EAR); below = eyes closed/squinting
    MOUTH_OPEN_RATIO_MAX: float = 0.15 # mouth aspect ratio (MAR); above = mouth open
    HEAD_TILT_MAX_DEG: float = 15.0    # max allowed roll (head tilt left/right) in degrees
    HEAD_YAW_MAX_DEG: float = 20.0     # max allowed yaw (face turned left/right) in degrees
    FACE_MESH_CONFIDENCE: float = 0.5  # min detection confidence for face mesh model

    # Glasses detection — eye region analysis
    GLASSES_EDGE_THRESHOLD: float = 15.0  # Canny lower threshold; glasses frames create strong edges
    GLASSES_EDGE_RATIO_MAX: float = 0.40  # max fraction of eye-region pixels that are edges; above = heavy frames/glare
    GLASSES_MIN_BRIGHTNESS: float = 80.0  # minimum avg brightness of eye region; below = dark sunglasses/tinted lenses

    # Auto-Cropper Target Settings
    TARGET_FACE_RATIO: float = 0.45       # target inner-face height as fraction of total image height
    TARGET_FACE_CENTER_X: float = 0.50    # perfectly horizontal centered
    TARGET_FACE_CENTER_Y: float = 0.45    # face slightly above vertical center (leaves room for shoulders)
    TARGET_RESOLUTION: int = 800          # final output resolution (800x800 square)
    
    # OCR Settings
    OCR_MIN_CHARS: int = 15               # Minimum number of detected characters to treat image as a document
    OCR_MIN_CONFIDENCE: float = 0.60      # Minimum average confidence score to pass readability check

    # Optional OpenAI Integration
    OPENAI_API_KEY: str = ""  # Set in .env to enable GPT-4o Vision pre-check

    # Supabase Storage Integration
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""

    # Webhook Security — used to sign outgoing payloads with HMAC-SHA256
    WEBHOOK_SECRET: str = ""  # Set in .env to enable payload signing

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

settings = Settings()
