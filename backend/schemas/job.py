"""Job search and matching schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class JobSearchRequest(BaseModel):
    keywords: str = Field(..., min_length=1)
    location: Optional[str] = None
    experience_min: Optional[float] = None
    experience_max: Optional[float] = None
    salary_min: Optional[float] = None
    work_mode: Optional[str] = Field(None, description="remote|hybrid|onsite|any")
    sources: Optional[List[str]] = Field(
        default=None,
        description="naukri,linkedin,indeed,hirect,foundit,wellfound",
    )
    max_results_per_source: int = Field(default=20, ge=1, le=50)


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    company: str
    location: Optional[str] = None
    work_mode: Optional[str] = None
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_raw: Optional[str] = None
    experience_min: Optional[float] = None
    experience_max: Optional[float] = None
    experience_raw: Optional[str] = None
    description: Optional[str] = None
    responsibilities: Optional[str] = None
    required_skills: Optional[List[str]] = None
    preferred_skills: Optional[List[str]] = None
    apply_url: Optional[str] = None
    job_url: Optional[str] = None
    is_easy_apply: bool
    match_score: Optional[float] = None
    posted_at: Optional[datetime] = None
    created_at: datetime
    source_name: Optional[str] = None


class JobMatchRequest(BaseModel):
    job_id: UUID
    resume_id: Optional[UUID] = None


class MatchResult(BaseModel):
    job_id: UUID
    match_score: float = Field(..., ge=0, le=100)
    missing_skills: List[str] = []
    pros: List[str] = []
    cons: List[str] = []
    recommendation: str
    skill_gap_analysis: Optional[Dict[str, Any]] = None


class JobListResponse(BaseModel):
    items: List[JobOut]
    total: int
    page: int
    page_size: int
