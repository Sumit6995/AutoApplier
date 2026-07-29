"""Resume upload, generate, optimize, download."""

from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse

from api.deps import CurrentUser, DbSession
from schemas.resume import (
    ResumeGenerateRequest,
    ResumeOptimizeRequest,
    ResumeOut,
    ResumeUploadResponse,
    ResumeVersionOut,
)
from services.resume_service import ResumeService
from utils.exceptions import AppError

router = APIRouter(prefix="/resume", tags=["resume"])


@router.post("/upload", response_model=ResumeUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    user: CurrentUser,
    db: DbSession,
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    set_primary: bool = Form(default=True),
):
    content = await file.read()
    try:
        resume = await ResumeService(db).upload(
            user.id,
            filename=file.filename or "resume.pdf",
            content=content,
            title=title,
            set_primary=set_primary,
        )
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return ResumeUploadResponse(
        id=resume.id,
        title=resume.title,
        file_name=resume.file_name,
        is_primary=resume.is_primary,
    )


@router.get("", response_model=list[ResumeOut])
async def list_resumes(user: CurrentUser, db: DbSession):
    from repositories.resume_repo import ResumeRepository

    return await ResumeRepository(db).list_for_user(user.id)


@router.post("/generate", response_model=ResumeOut)
async def generate_resume(payload: ResumeGenerateRequest, user: CurrentUser, db: DbSession):
    try:
        return await ResumeService(db).generate_for_job(
            user.id,
            payload.job_id,
            base_resume_id=payload.base_resume_id,
            emphasis=payload.emphasis,
        )
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/optimize", response_model=ResumeOut)
async def optimize_resume(payload: ResumeOptimizeRequest, user: CurrentUser, db: DbSession):
    try:
        return await ResumeService(db).optimize(
            user.id,
            payload.resume_id,
            job_description=payload.job_description,
            instructions=payload.instructions,
        )
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/{resume_id}/download")
async def download_resume(resume_id: UUID, user: CurrentUser, db: DbSession):
    from repositories.resume_repo import ResumeRepository

    resume = await ResumeRepository(db).get_by_id(resume_id)
    if not resume or resume.user_id != user.id:
        raise HTTPException(status_code=404, detail="Resume not found")
    try:
        path = ResumeService(db).get_pdf_path(resume)
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return FileResponse(path, filename=Path(path).name, media_type="application/pdf")


@router.get("/{resume_id}/versions", response_model=list[ResumeVersionOut])
async def resume_versions(resume_id: UUID, user: CurrentUser, db: DbSession):
    from repositories.resume_repo import ResumeRepository

    resumes = await ResumeRepository(db).list_for_user(user.id)
    resume = next((r for r in resumes if r.id == resume_id), None)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume.versions
