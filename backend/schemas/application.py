"""Application, cover letter, and apply schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CoverLetterRequest(BaseModel):
    job_id: UUID
    resume_id: Optional[UUID] = None
    tone: str = Field(default="professional", description="professional|enthusiastic|concise")


class CoverLetterResponse(BaseModel):
    job_id: UUID
    cover_letter: str
    application_id: Optional[UUID] = None


class HRMessageRequest(BaseModel):
    job_id: UUID
    message_type: str = Field(..., description="linkedin|email|recruiter")
    resume_id: Optional[UUID] = None


class HRMessageResponse(BaseModel):
    job_id: UUID
    message_type: str
    message: str


class ApplyRequest(BaseModel):
    job_id: UUID
    resume_id: Optional[UUID] = None
    application_id: Optional[UUID] = None
    confirm_submit: bool = Field(
        default=False,
        description="Must be True only after user reviews and confirms final submit",
    )


class ApplyResponse(BaseModel):
    application_id: UUID
    status: str
    message: str
    requires_confirmation: bool = False
    apply_session: Optional[Dict[str, Any]] = None


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    job_id: UUID
    resume_id: Optional[UUID] = None
    status: str
    match_score: Optional[float] = None
    missing_skills: Optional[List[str]] = None
    pros: Optional[List[str]] = None
    cons: Optional[List[str]] = None
    recommendation: Optional[str] = None
    cover_letter: Optional[str] = None
    applied_at: Optional[datetime] = None
    interview_at: Optional[datetime] = None
    follow_up_at: Optional[datetime] = None
    notes: Optional[str] = None
    created_at: datetime


class ApplicationStatusUpdate(BaseModel):
    status: str
    notes: Optional[str] = None
    interview_at: Optional[datetime] = None
