"""Agent execution log ORM model."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.session import Base
from database.types import GUID, JSONDoc
from models.base import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from models.user import User


class AgentLog(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "agent_logs"

    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    run_id: Mapped[uuid.UUID] = mapped_column(GUID(), nullable=False, index=True)
    node_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    input_payload: Mapped[Optional[dict]] = mapped_column(JSONDoc, nullable=True)
    output_payload: Mapped[Optional[dict]] = mapped_column(JSONDoc, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    job_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), nullable=True)
    application_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="agent_logs")
