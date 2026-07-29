"""Apply workflow service wrapping Playwright assistant + DB updates."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from models.application import Application
from models.base import ApplicationStatus, NotificationChannel, NotificationType
from automation.apply_assistant import ApplyAssistant
from repositories.application_repo import ApplicationRepository
from repositories.job_repo import JobRepository
from repositories.resume_repo import ResumeRepository
from repositories.user_repo import UserRepository
from schemas.application import ApplyResponse
from services.notification_service import NotificationService
from utils.exceptions import NotFoundError, ValidationError
from utils.logging import get_logger

logger = get_logger(__name__)


class ApplyService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.jobs = JobRepository(session)
        self.users = UserRepository(session)
        self.resumes = ResumeRepository(session)
        self.applications = ApplicationRepository(session)
        self.assistant = ApplyAssistant()
        self.notifications = NotificationService(session)

    async def apply(
        self,
        user_id: UUID,
        job_id: UUID,
        *,
        resume_id: Optional[UUID] = None,
        application_id: Optional[UUID] = None,
        confirm_submit: bool = False,
    ) -> ApplyResponse:
        job = await self.jobs.get_by_id(job_id)
        user = await self.users.get_by_id(user_id)
        if not job or not user:
            raise NotFoundError("Job or user not found")
        if not job.apply_url and not job.job_url:
            raise ValidationError("Job has no apply URL")

        app = None
        if application_id:
            app = await self.applications.get_by_id(application_id)
        if not app:
            app = await self.applications.get_for_user_job(user_id, job_id)
        if not app:
            app = Application(
                user_id=user_id,
                job_id=job_id,
                status=ApplicationStatus.READY_TO_APPLY.value,
            )
            app = await self.applications.add(app)

        if confirm_submit:
            return await self._confirm(user_id, app)

        resume = None
        if resume_id:
            resume = await self.resumes.get_by_id(resume_id)
        elif app.resume_id:
            resume = await self.resumes.get_by_id(app.resume_id)
        else:
            resume = await self.resumes.get_primary(user_id)

        profile = {
            "full_name": user.full_name,
            "email": user.email,
            "phone": user.phone,
        }
        state = await self.assistant.prepare_application(
            user_id=user_id,
            job_id=job_id,
            application_id=app.id,
            apply_url=job.apply_url or job.job_url or "",
            profile=profile,
            resume_path=resume.file_path if resume else None,
            cover_letter_text=app.cover_letter,
        )

        app.status = ApplicationStatus.AWAITING_CONFIRMATION.value
        app.apply_session = {
            "session_id": state.session_id,
            "status": state.status,
            "filled_fields": state.filled_fields,
            "notes": state.notes,
            "captcha_detected": state.captcha_detected,
            "job_id": str(job_id),
        }
        if resume:
            app.resume_id = resume.id
        await self.session.flush()

        msg = (
            "CAPTCHA detected — complete it manually, then confirm."
            if state.captcha_detected
            else "Form filled. Review and confirm before final submit."
        )
        return ApplyResponse(
            application_id=app.id,
            status=app.status,
            message=msg,
            requires_confirmation=True,
            apply_session=app.apply_session,
        )

    async def _confirm(self, user_id: UUID, app: Application) -> ApplyResponse:
        session_data = app.apply_session or {}
        session_id = session_data.get("session_id")
        if not session_id:
            raise ValidationError("No apply session to confirm — call apply without confirm first")

        state = await self.assistant.confirm_and_submit(session_id)
        app.status = ApplicationStatus.APPLIED.value
        app.applied_at = datetime.now(timezone.utc)
        app.follow_up_at = datetime.now(timezone.utc) + timedelta(days=7)
        app.apply_session = {
            **session_data,
            "status": state.status,
            "notes": state.notes,
            "confirmed_at": datetime.now(timezone.utc).isoformat(),
        }
        await self.session.flush()

        await self.notifications.notify(
            user_id=user_id,
            channel=NotificationChannel.IN_APP.value,
            notification_type=NotificationType.APPLICATION_COMPLETED.value,
            title="Application submitted",
            body=f"Application {app.id} marked as applied after your confirmation.",
            payload={"application_id": str(app.id)},
        )
        logger.info("application_confirmed", application_id=str(app.id))
        return ApplyResponse(
            application_id=app.id,
            status=app.status,
            message="Submitted after confirmation.",
            requires_confirmation=False,
            apply_session=app.apply_session,
        )
