"""User ORM model."""

from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.session import Base
from database.types import JSONDoc, JSONList
from models.base import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from models.resume import Resume
    from models.application import Application
    from models.notification import Notification
    from models.agent_log import AgentLog
    from models.skill import Skill


class User(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    current_ctc: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    expected_ctc: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    notice_period_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    experience_years: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    preferred_locations: Mapped[Optional[list]] = mapped_column(JSONList, nullable=True)
    preferred_job_titles: Mapped[Optional[list]] = mapped_column(JSONList, nullable=True)
    preferred_work_modes: Mapped[Optional[list]] = mapped_column(JSONList, nullable=True)

    linkedin_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    github_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    portfolio_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    profile_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extra_profile: Mapped[Optional[dict]] = mapped_column(JSONDoc, nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    telegram_chat_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Scheduler preferences
    search_interval_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    auto_search_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    resumes: Mapped[List["Resume"]] = relationship(
        "Resume", back_populates="user", cascade="all, delete-orphan"
    )
    applications: Mapped[List["Application"]] = relationship(
        "Application", back_populates="user", cascade="all, delete-orphan"
    )
    notifications: Mapped[List["Notification"]] = relationship(
        "Notification", back_populates="user", cascade="all, delete-orphan"
    )
    agent_logs: Mapped[List["AgentLog"]] = relationship(
        "AgentLog", back_populates="user", cascade="all, delete-orphan"
    )
    skills: Mapped[List["Skill"]] = relationship(
        "Skill", back_populates="user", cascade="all, delete-orphan"
    )
