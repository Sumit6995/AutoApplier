"""Job and job-source repositories."""

from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.job import Job, JobSource
from repositories.base import BaseRepository


class JobSourceRepository(BaseRepository[JobSource]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(JobSource, session)

    async def get_by_name(self, name: str) -> Optional[JobSource]:
        result = await self.session.execute(select(JobSource).where(JobSource.name == name))
        return result.scalar_one_or_none()

    async def list_enabled(self) -> Sequence[JobSource]:
        result = await self.session.execute(
            select(JobSource).where(JobSource.is_enabled.is_(True))
        )
        return result.scalars().all()


class JobRepository(BaseRepository[Job]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Job, session)

    async def get_by_external(self, source_id: UUID, external_id: str) -> Optional[Job]:
        stmt = select(Job).where(Job.source_id == source_id, Job.external_id == external_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def search(
        self,
        *,
        q: Optional[str] = None,
        location: Optional[str] = None,
        work_mode: Optional[str] = None,
        min_score: Optional[float] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[Sequence[Job], int]:
        stmt: Select = select(Job).options(selectinload(Job.source)).where(Job.is_active.is_(True))
        count_stmt = select(func.count()).select_from(Job).where(Job.is_active.is_(True))

        if q:
            pattern = f"%{q}%"
            filt = or_(Job.title.ilike(pattern), Job.company.ilike(pattern), Job.description.ilike(pattern))
            stmt = stmt.where(filt)
            count_stmt = count_stmt.where(filt)
        if location:
            stmt = stmt.where(Job.location.ilike(f"%{location}%"))
            count_stmt = count_stmt.where(Job.location.ilike(f"%{location}%"))
        if work_mode and work_mode != "any":
            stmt = stmt.where(Job.work_mode == work_mode)
            count_stmt = count_stmt.where(Job.work_mode == work_mode)
        if min_score is not None:
            stmt = stmt.where(Job.match_score >= min_score)
            count_stmt = count_stmt.where(Job.match_score >= min_score)

        total = int((await self.session.execute(count_stmt)).scalar_one())
        stmt = (
            stmt.order_by(Job.match_score.desc().nullslast(), Job.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = (await self.session.execute(stmt)).scalars().all()
        return items, total

    async def upsert_from_search(
        self,
        *,
        source: JobSource,
        external_id: str,
        defaults: dict,
    ) -> Job:
        existing = await self.get_by_external(source.id, external_id)
        if existing:
            for key, value in defaults.items():
                if value is not None:
                    setattr(existing, key, value)
            await self.session.flush()
            await self.session.refresh(existing)
            return existing
        job = Job(source_id=source.id, external_id=external_id, **defaults)
        return await self.add(job)
