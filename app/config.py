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
    FACE_HEIGHT_RATIO_MAX: float = 0.80
    FACE_CENTER_X_MIN: float = 0.35
    FACE_CENTER_X_MAX: float = 0.65
    FACE_CENTER_Y_MIN: float = 0.25
    FACE_CENTER_Y_MAX: float = 0.65

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

settings = Settings()
