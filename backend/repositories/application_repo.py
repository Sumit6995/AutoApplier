"""Application repository."""

from datetime import date, datetime, timedelta, timezone
from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.application import Application
from models.job import Job
from repositories.base import BaseRepository


class ApplicationRepository(BaseRepository[Application]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Application, session)

    async def get_for_user_job(self, user_id: UUID, job_id: UUID) -> Optional[Application]:
        stmt = select(Application).where(
            Application.user_id == user_id, Application.job_id == job_id
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_user(
        self, user_id: UUID, *, status: Optional[str] = None, limit: int = 100
    ) -> Sequence[Application]:
        stmt = (
            select(Application)
            .where(Application.user_id == user_id)
            .options(selectinload(Application.job))
            .order_by(Application.updated_at.desc())
            .limit(limit)
        )
        if status:
            stmt = stmt.where(Application.status == status)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def count_by_status(self, user_id: UUID) -> dict[str, int]:
        stmt = (
            select(Application.status, func.count())
            .where(Application.user_id == user_id)
            .group_by(Application.status)
        )
        result = await self.session.execute(stmt)
        return {row[0]: int(row[1]) for row in result.all()}

    async def applications_per_day(self, user_id: UUID, days: int = 30) -> list[tuple[date, int]]:
        since = datetime.now(timezone.utc) - timedelta(days=days)
        # Portable date truncation (works on SQLite + Postgres)
        day_col = func.date(Application.applied_at)
        stmt = (
            select(day_col, func.count())
            .where(
                Application.user_id == user_id,
                Application.applied_at.is_not(None),
                Application.applied_at >= since,
            )
            .group_by(day_col)
            .order_by(day_col)
        )
        result = await self.session.execute(stmt)
        rows: list[tuple[date, int]] = []
        for row in result.all():
            day_val = row[0]
            if isinstance(day_val, str):
                day_val = date.fromisoformat(day_val)
            elif isinstance(day_val, datetime):
                day_val = day_val.date()
            rows.append((day_val, int(row[1])))
        return rows

    async def company_distribution(self, user_id: UUID, limit: int = 10) -> list[tuple[str, int]]:
        stmt = (
            select(Job.company, func.count())
            .join(Application, Application.job_id == Job.id)
            .where(Application.user_id == user_id)
            .group_by(Job.company)
            .order_by(func.count().desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return [(row[0], int(row[1])) for row in result.all()]

    async def due_follow_ups(self) -> Sequence[Application]:
        now = datetime.now(timezone.utc)
        stmt = select(Application).where(
            Application.follow_up_at.is_not(None),
            Application.follow_up_at <= now,
            Application.follow_up_sent.is_(False),
            Application.status == "applied",
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
