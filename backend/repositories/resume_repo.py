"""Resume repository."""

from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.resume import Resume, ResumeVersion
from repositories.base import BaseRepository


class ResumeRepository(BaseRepository[Resume]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Resume, session)

    async def list_for_user(self, user_id: UUID) -> Sequence[Resume]:
        stmt = (
            select(Resume)
            .where(Resume.user_id == user_id)
            .options(selectinload(Resume.versions))
            .order_by(Resume.is_primary.desc(), Resume.updated_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_primary(self, user_id: UUID) -> Optional[Resume]:
        stmt = select(Resume).where(Resume.user_id == user_id, Resume.is_primary.is_(True))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def clear_primary(self, user_id: UUID) -> None:
        resumes = await self.list_for_user(user_id)
        for r in resumes:
            r.is_primary = False
        await self.session.flush()

    async def add_version(
        self,
        resume: Resume,
        *,
        content_text: Optional[str],
        structured_content: Optional[dict],
        file_path: Optional[str],
        change_summary: str,
        created_by: str = "ai",
    ) -> ResumeVersion:
        next_num = (max((v.version_number for v in resume.versions), default=0) + 1) if resume.versions else 1
        version = ResumeVersion(
            resume_id=resume.id,
            version_number=next_num,
            content_text=content_text,
            structured_content=structured_content,
            file_path=file_path,
            change_summary=change_summary,
            created_by=created_by,
        )
        self.session.add(version)
        await self.session.flush()
        return version
