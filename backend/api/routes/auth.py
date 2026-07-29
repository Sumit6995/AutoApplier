"""Auth routes: register, login, refresh, profile."""

from fastapi import APIRouter, status

from api.deps import CurrentUser, DbSession
from schemas.user import (
    LoginRequest,
    RegisterRequest,
    SkillCreate,
    SkillOut,
    TokenResponse,
    UserOut,
    UserProfileUpdate,
)
from services.auth_service import AuthService
from utils.exceptions import AppError

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, db: DbSession):
    try:
        user = await AuthService(db).register(payload)
        return user
    except AppError as exc:
        from fastapi import HTTPException

        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: DbSession):
    try:
        return await AuthService(db).login(payload.email, payload.password)
    except AppError as exc:
        from fastapi import HTTPException

        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


# Spec alias: POST /login
login_alias = APIRouter(tags=["auth"])


@login_alias.post("/login", response_model=TokenResponse)
async def login_root(payload: LoginRequest, db: DbSession):
    return await login(payload, db)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(refresh_token: str, db: DbSession):
    try:
        return await AuthService(db).refresh(refresh_token)
    except AppError as exc:
        from fastapi import HTTPException

        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser):
    return user


@router.patch("/me", response_model=UserOut)
async def update_me(payload: UserProfileUpdate, user: CurrentUser, db: DbSession):
    try:
        return await AuthService(db).update_profile(user.id, payload)
    except AppError as exc:
        from fastapi import HTTPException

        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/me/skills", response_model=SkillOut, status_code=status.HTTP_201_CREATED)
async def add_skill(payload: SkillCreate, user: CurrentUser, db: DbSession):
    skill = await AuthService(db).add_skill(user.id, **payload.model_dump())
    return skill
