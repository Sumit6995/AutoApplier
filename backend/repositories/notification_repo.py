"""Notification and agent-log repositories."""

from typing import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.agent_log import AgentLog
from models.notification import Notification
from repositories.base import BaseRepository


class NotificationRepository(BaseRepository[Notification]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Notification, session)

    async def list_for_user(
        self, user_id: UUID, *, unread_only: bool = False, limit: int = 50
    ) -> Sequence[Notification]:
        stmt = (
            select(Notification)
            .where(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc())
            .limit(limit)
        )
        if unread_only:
            stmt = stmt.where(Notification.is_read.is_(False))
        result = await self.session.execute(stmt)
        return result.scalars().all()


class AgentLogRepository(BaseRepository[AgentLog]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(AgentLog, session)

    async def list_for_run(self, run_id: UUID) -> Sequence[AgentLog]:
        stmt = (
            select(AgentLog)
            .where(AgentLog.run_id == run_id)
            .order_by(AgentLog.created_at.asc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
