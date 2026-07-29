"""User repository."""

from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.user import User
from repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(User, session)

    async def get_by_email(self, email: str) -> Optional[User]:
        stmt = select(User).where(User.email == email.lower()).options(selectinload(User.skills))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_with_skills(self, user_id: UUID) -> Optional[User]:
        stmt = select(User).where(User.id == user_id).options(selectinload(User.skills))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_auto_search_users(self) -> list[User]:
        stmt = select(User).where(User.auto_search_enabled.is_(True), User.is_active.is_(True))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
