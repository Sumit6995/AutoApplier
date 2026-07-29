"""Dashboard and notification schemas."""

from datetime import date, datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class StatusCount(BaseModel):
    status: str
    count: int


class DailyApplication(BaseModel):
    day: date
    count: int


class CompanyDistribution(BaseModel):
    company: str
    count: int


class DashboardResponse(BaseModel):
    total_jobs: int
    applied: int
    rejected: int
    interview: int
    offer: int
    saved: int
    success_rate: float
    applications_per_day: List[DailyApplication]
    company_distribution: List[CompanyDistribution]
    status_breakdown: List[StatusCount]


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    channel: str
    notification_type: str
    title: str
    body: str
    is_read: bool
    is_sent: bool
    created_at: datetime
    payload: Optional[Dict[str, Any]] = None


class InterviewPrepRequest(BaseModel):
    job_id: UUID
    resume_id: Optional[UUID] = None
    num_questions: int = 10


class InterviewPrepResponse(BaseModel):
    job_id: UUID
    questions: List[Dict[str, Any]]
    tips: List[str]
