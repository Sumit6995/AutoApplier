"""Authentication and user profile schemas."""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: str = Field(..., min_length=2, max_length=255)
    phone: Optional[str] = None


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    current_ctc: Optional[float] = None
    expected_ctc: Optional[float] = None
    notice_period_days: Optional[int] = None
    experience_years: Optional[float] = None
    preferred_locations: Optional[List[str]] = None
    preferred_job_titles: Optional[List[str]] = None
    preferred_work_modes: Optional[List[str]] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    profile_summary: Optional[str] = None
    search_interval_minutes: Optional[int] = Field(None, description="15, 30, or 60")
    auto_search_enabled: Optional[bool] = None
    telegram_chat_id: Optional[str] = None


class SkillCreate(BaseModel):
    name: str
    category: Optional[str] = None
    proficiency: Optional[int] = Field(None, ge=1, le=5)
    years_experience: Optional[float] = None


class SkillOut(SkillCreate):
    model_config = ConfigDict(from_attributes=True)
    id: UUID


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    full_name: str
    phone: Optional[str] = None
    current_ctc: Optional[float] = None
    expected_ctc: Optional[float] = None
    notice_period_days: Optional[int] = None
    experience_years: Optional[float] = None
    preferred_locations: Optional[List[str]] = None
    preferred_job_titles: Optional[List[str]] = None
    preferred_work_modes: Optional[List[str]] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    profile_summary: Optional[str] = None
    search_interval_minutes: int
    auto_search_enabled: bool
    is_active: bool
    created_at: datetime
    skills: List[SkillOut] = []
