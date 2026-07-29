"""Authentication and user profile service."""

from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from models.skill import Skill
from models.user import User
from repositories.user_repo import UserRepository
from schemas.user import RegisterRequest, UserProfileUpdate
from utils.exceptions import ConflictError, NotFoundError, UnauthorizedError
from utils.jwt import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from utils.logging import get_logger

logger = get_logger(__name__)


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def register(self, data: RegisterRequest) -> User:
        existing = await self.users.get_by_email(data.email)
        if existing:
            raise ConflictError("Email already registered")
        user = User(
            email=data.email.lower(),
            hashed_password=hash_password(data.password),
            full_name=data.full_name,
            phone=data.phone,
        )
        user = await self.users.add(user)
        # Prevent lazy-load during response serialization (async safety)
        user.__dict__["skills"] = []
        logger.info("user_registered", user_id=str(user.id), email=user.email)
        return user

    async def login(self, email: str, password: str) -> dict[str, str]:
        user = await self.users.get_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            raise UnauthorizedError("Invalid email or password")
        if not user.is_active:
            raise UnauthorizedError("Account is disabled")
        return {
            "access_token": create_access_token(user.id, {"email": user.email}),
            "refresh_token": create_refresh_token(user.id),
            "token_type": "bearer",
        }

    async def refresh(self, refresh_token: str) -> dict[str, str]:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise UnauthorizedError("Invalid refresh token")
        user_id = payload.get("sub")
        user = await self.users.get_by_id(UUID(user_id))
        if not user or not user.is_active:
            raise UnauthorizedError("User not found")
        return {
            "access_token": create_access_token(user.id, {"email": user.email}),
            "refresh_token": create_refresh_token(user.id),
            "token_type": "bearer",
        }

    async def get_profile(self, user_id: UUID) -> User:
        user = await self.users.get_with_skills(user_id)
        if not user:
            raise NotFoundError("User not found")
        return user

    async def update_profile(self, user_id: UUID, data: UserProfileUpdate) -> User:
        user = await self.get_profile(user_id)
        updates = data.model_dump(exclude_unset=True)
        if "search_interval_minutes" in updates:
            interval = updates["search_interval_minutes"]
            if interval not in (15, 30, 60):
                raise ConflictError("search_interval_minutes must be 15, 30, or 60")
        for key, value in updates.items():
            setattr(user, key, value)
        await self.session.flush()
        refreshed = await self.users.get_with_skills(user_id)
        return refreshed or user

    async def add_skill(self, user_id: UUID, name: str, **kwargs) -> Skill:
        user = await self.get_profile(user_id)
        skill = Skill(user_id=user.id, name=name, **kwargs)
        self.session.add(skill)
        await self.session.flush()
        await self.session.refresh(skill)
        return skill
