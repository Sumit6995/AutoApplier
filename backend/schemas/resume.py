"""Resume-related schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ResumeUploadResponse(BaseModel):
    id: UUID
    title: str
    file_name: Optional[str]
    is_primary: bool
    message: str = "Resume uploaded successfully"


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    file_name: Optional[str] = None
    file_path: Optional[str] = None
    content_text: Optional[str] = None
    structured_content: Optional[Dict[str, Any]] = None
    is_primary: bool
    is_ai_generated: bool
    target_job_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime


class ResumeGenerateRequest(BaseModel):
    job_id: UUID
    base_resume_id: Optional[UUID] = None
    emphasis: Optional[List[str]] = Field(
        default=None, description="Skills or themes to emphasize"
    )


class ResumeOptimizeRequest(BaseModel):
    resume_id: UUID
    job_description: Optional[str] = None
    instructions: Optional[str] = None


class ResumeVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    resume_id: UUID
    version_number: int
    change_summary: Optional[str] = None
    created_by: str
    created_at: datetime
