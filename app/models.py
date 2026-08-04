import uuid
from datetime import datetime, timezone
import enum
from sqlalchemy import Column, String, Float, DateTime, Enum, JSON, Boolean
from app.database import Base

class JobStatus(str, enum.Enum):
    UPLOADED = "UPLOADED"
    VALIDATING = "VALIDATING"
    PASSED = "PASSED"
    FAILED = "FAILED"
    ERROR = "ERROR"

def get_utc_now():
    return datetime.now(timezone.utc)

class ImageJob(Base):
    __tablename__ = "image_jobs"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    original_filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    status = Column(Enum(JobStatus), default=JobStatus.UPLOADED, nullable=False)
    compliance_score = Column(Float, nullable=True)
    validation_results = Column(JSON, nullable=True)
    issues_detected = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=get_utc_now, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    corrected_file_path = Column(String, nullable=True)
    auto_corrected = Column(Boolean, default=False, nullable=False)
    can_be_corrected = Column(Boolean, default=False, nullable=False)
    user_id = Column(String, nullable=True) # nullable for backwards compatibility with existing jobs
    webhook_url = Column(String, nullable=True)
    extracted_data = Column(JSON, nullable=True)

class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    created_at = Column(DateTime, default=get_utc_now, nullable=False)
