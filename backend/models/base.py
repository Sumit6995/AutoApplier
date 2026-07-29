"""Shared ORM mixins and enums."""

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from database.types import GUID


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TimestampMixin:
    """Created/updated timestamps."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class UUIDPrimaryKeyMixin:
    """UUID primary key."""

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        primary_key=True,
        default=uuid.uuid4,
    )


class WorkMode(str, enum.Enum):
    REMOTE = "remote"
    HYBRID = "hybrid"
    ONSITE = "onsite"
    ANY = "any"


class ApplicationStatus(str, enum.Enum):
    SAVED = "saved"
    MATCHED = "matched"
    RESUME_GENERATED = "resume_generated"
    COVER_LETTER_GENERATED = "cover_letter_generated"
    READY_TO_APPLY = "ready_to_apply"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    APPLIED = "applied"
    INTERVIEW = "interview"
    REJECTED = "rejected"
    OFFER = "offer"
    WITHDRAWN = "withdrawn"


class JobSourceName(str, enum.Enum):
    NAUKRI = "naukri"
    LINKEDIN = "linkedin"
    INDEED = "indeed"
    HIRECT = "hirect"
    FOUNDIT = "foundit"
    WELLFOUND = "wellfound"
    MANUAL = "manual"


class NotificationChannel(str, enum.Enum):
    TELEGRAM = "telegram"
    EMAIL = "email"
    DESKTOP = "desktop"
    IN_APP = "in_app"


class NotificationType(str, enum.Enum):
    NEW_MATCHING_JOB = "new_matching_job"
    INTERVIEW = "interview"
    APPLICATION_COMPLETED = "application_completed"
    FOLLOW_UP = "follow_up"
    SYSTEM = "system"


class AgentNodeStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    WAITING = "waiting"
    SKIPPED = "skipped"
