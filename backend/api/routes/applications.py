"""Cover letter, HR messages, apply, applications, agent, dashboard."""

from uuid import UUID

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from agents.job_agent import JobApplicationAgent
from api.deps import CurrentUser, DbSession
from schemas.application import (
    ApplicationOut,
    ApplicationStatusUpdate,
    ApplyRequest,
    ApplyResponse,
    CoverLetterRequest,
    CoverLetterResponse,
    HRMessageRequest,
    HRMessageResponse,
)
from schemas.dashboard import DashboardResponse, InterviewPrepRequest, InterviewPrepResponse, NotificationOut
from services.apply_service import ApplyService
from services.cover_letter_service import CoverLetterService
from services.dashboard_service import DashboardService
from services.interview_service import InterviewPrepService
from utils.exceptions import AppError

router = APIRouter(tags=["applications"])


@router.post("/cover-letter", response_model=CoverLetterResponse)
async def cover_letter(payload: CoverLetterRequest, user: CurrentUser, db: DbSession):
    try:
        letter = await CoverLetterService(db).generate(
            user.id, payload.job_id, payload.resume_id, payload.tone
        )
        return CoverLetterResponse(job_id=payload.job_id, cover_letter=letter)
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/hr-message", response_model=HRMessageResponse)
async def hr_message(payload: HRMessageRequest, user: CurrentUser, db: DbSession):
    try:
        msg = await CoverLetterService(db).generate_hr_message(
            user.id, payload.job_id, payload.message_type, payload.resume_id
        )
        return HRMessageResponse(job_id=payload.job_id, message_type=payload.message_type, message=msg)
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/apply", response_model=ApplyResponse)
async def apply(payload: ApplyRequest, user: CurrentUser, db: DbSession):
    try:
        return await ApplyService(db).apply(
            user.id,
            payload.job_id,
            resume_id=payload.resume_id,
            application_id=payload.application_id,
            confirm_submit=payload.confirm_submit,
        )
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/applications", response_model=list[ApplicationOut])
async def list_applications(user: CurrentUser, db: DbSession, status: str | None = None):
    from repositories.application_repo import ApplicationRepository

    return await ApplicationRepository(db).list_for_user(user.id, status=status)


@router.patch("/applications/{application_id}", response_model=ApplicationOut)
async def update_application(
    application_id: UUID, payload: ApplicationStatusUpdate, user: CurrentUser, db: DbSession
):
    from repositories.application_repo import ApplicationRepository

    repo = ApplicationRepository(db)
    app = await repo.get_by_id(application_id)
    if not app or app.user_id != user.id:
        raise HTTPException(status_code=404, detail="Application not found")
    app.status = payload.status
    if payload.notes is not None:
        app.notes = payload.notes
    if payload.interview_at is not None:
        app.interview_at = payload.interview_at
    await db.flush()
    await db.refresh(app)
    return app


@router.get("/dashboard", response_model=DashboardResponse)
async def dashboard(user: CurrentUser, db: DbSession):
    return await DashboardService(db).get_dashboard(user.id)


@router.get("/applications/export")
async def export_applications(user: CurrentUser, db: DbSession):
    data = await DashboardService(db).export_excel(user.id)
    return StreamingResponse(
        iter([data]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=applications.xlsx"},
    )


@router.get("/notifications", response_model=list[NotificationOut])
async def notifications(user: CurrentUser, db: DbSession, unread_only: bool = False):
    from repositories.notification_repo import NotificationRepository

    return await NotificationRepository(db).list_for_user(user.id, unread_only=unread_only)


@router.post("/interview-prep", response_model=InterviewPrepResponse)
async def interview_prep(payload: InterviewPrepRequest, user: CurrentUser, db: DbSession):
    try:
        data = await InterviewPrepService(db).generate(
            user.id, payload.job_id, payload.resume_id, payload.num_questions
        )
        return InterviewPrepResponse(
            job_id=payload.job_id,
            questions=data.get("questions") or [],
            tips=data.get("tips") or [],
        )
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/agent/run")
async def run_agent(
    user: CurrentUser,
    db: DbSession,
    keywords: str,
    location: str | None = None,
    work_mode: str | None = None,
    confirm_submit: bool = False,
):
    """Run the LangGraph job application agent (stops before submit unless confirmed)."""
    agent = JobApplicationAgent(db)
    return await agent.run(
        user.id,
        keywords=keywords,
        location=location,
        work_mode=work_mode,
        confirm_submit=confirm_submit,
    )
