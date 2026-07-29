"""Application ORM model."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.session import Base
from database.types import GUID, JSONDoc
from models.base import ApplicationStatus, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from models.user import User
    from models.job import Job
    from models.resume import Resume


class Application(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "applications"

    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    resume_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(50), default=ApplicationStatus.SAVED.value, nullable=False, index=True
    )

    match_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    missing_skills: Mapped[Optional[list]] = mapped_column(JSONDoc, nullable=True)
    pros: Mapped[Optional[list]] = mapped_column(JSONDoc, nullable=True)
    cons: Mapped[Optional[list]] = mapped_column(JSONDoc, nullable=True)
    recommendation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    skill_gap_analysis: Mapped[Optional[dict]] = mapped_column(JSONDoc, nullable=True)

    cover_letter: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cover_letter_path: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)

    linkedin_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    email_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recruiter_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    applied_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    interview_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    follow_up_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    follow_up_sent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    interview_prep: Mapped[Optional[dict]] = mapped_column(JSONDoc, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    apply_session: Mapped[Optional[dict]] = mapped_column(JSONDoc, nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="applications")
    job: Mapped["Job"] = relationship("Job", back_populates="applications")
    resume: Mapped[Optional["Resume"]] = relationship("Resume")
