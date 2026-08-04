from pydantic import BaseModel, ConfigDict, Field
from typing import List, Dict, Any, Optional
from datetime import datetime

class CheckResult(BaseModel):
    check_name: str
    passed: bool
    score: float
    fixable: bool
    message: str
    details: Dict[str, Any] = Field(default_factory=dict)

class UploadResponse(BaseModel):
    job_id: str
    status: str
    message: str

class JobReport(BaseModel):
    job_id: str = Field(validation_alias="id")
    original_filename: str
    status: str
    compliance_score: Optional[float] = None
    validation_results: Optional[List[Dict[str, Any]]] = None
    issues_detected: Optional[List[Any]] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    file_path: Optional[str] = None
    corrected_file_path: Optional[str] = None
    auto_corrected: bool = False
    can_be_corrected: bool = False
    webhook_url: Optional[str] = None
    extracted_data: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)

class TopIssue(BaseModel):
    issue: str
    count: int

class AnalyticsResponse(BaseModel):
    total_submissions: int
    pass_rate: float
    average_compliance_score: float
    auto_correction_rate: float
    top_failure_reasons: List[TopIssue]

# Authentication Schemas
class UserCreate(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: str
    username: str
    created_at: str

class Token(BaseModel):
    access_token: str
    token_type: str
