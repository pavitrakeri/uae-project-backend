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

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

settings = Settings()
