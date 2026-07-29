"""Cover letter and HR outreach message generation."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from models.base import ApplicationStatus
from repositories.application_repo import ApplicationRepository
from repositories.job_repo import JobRepository
from repositories.resume_repo import ResumeRepository
from repositories.user_repo import UserRepository
from services.ai_client import AIClient, get_ai_client
from utils.exceptions import NotFoundError
from utils.logging import get_logger

logger = get_logger(__name__)


class CoverLetterService:
    def __init__(self, session: AsyncSession, ai: Optional[AIClient] = None) -> None:
        self.session = session
        self.ai = ai or get_ai_client()
        self.jobs = JobRepository(session)
        self.resumes = ResumeRepository(session)
        self.users = UserRepository(session)
        self.applications = ApplicationRepository(session)

    async def generate(
        self,
        user_id: UUID,
        job_id: UUID,
        resume_id: Optional[UUID] = None,
        tone: str = "professional",
    ) -> str:
        user = await self.users.get_by_id(user_id)
        job = await self.jobs.get_by_id(job_id)
        if not user or not job:
            raise NotFoundError("User or job not found")

        resume = None
        if resume_id:
            resume = await self.resumes.get_by_id(resume_id)
        if not resume:
            resume = await self.resumes.get_primary(user_id)

        letter = await self._write_cover_letter(
            name=user.full_name,
            role=job.title,
            company=job.company,
            resume_text=(resume.content_text if resume else "") or user.profile_summary or "",
            jd=job.description or "",
            tone=tone,
        )

        app = await self.applications.get_for_user_job(user_id, job_id)
        if not app:
            from models.application import Application

            app = Application(
                user_id=user_id,
                job_id=job_id,
                resume_id=resume.id if resume else None,
                status=ApplicationStatus.COVER_LETTER_GENERATED.value,
            )
            app = await self.applications.add(app)

        app.cover_letter = letter
        app.status = ApplicationStatus.COVER_LETTER_GENERATED.value
        await self.session.flush()
        logger.info("cover_letter_generated", job_id=str(job_id))
        return letter

    async def generate_hr_message(
        self,
        user_id: UUID,
        job_id: UUID,
        message_type: str,
        resume_id: Optional[UUID] = None,
    ) -> str:
        user = await self.users.get_by_id(user_id)
        job = await self.jobs.get_by_id(job_id)
        if not user or not job:
            raise NotFoundError("User or job not found")

        templates = {
            "linkedin": (
                "Write a short LinkedIn connection/InMail message (under 300 chars) "
                "expressing interest in the role. Polite, no spam."
            ),
            "email": (
                "Write a concise professional email to a recruiter about the role. "
                "Include subject line as first line 'Subject: ...'."
            ),
            "recruiter": (
                "Write a brief recruiter follow-up message after applying. Friendly and specific."
            ),
        }
        instruction = templates.get(message_type)
        if not instruction:
            raise NotFoundError("message_type must be linkedin|email|recruiter")

        message = await self._write_message(
            instruction=instruction,
            name=user.full_name,
            role=job.title,
            company=job.company,
        )

        app = await self.applications.get_for_user_job(user_id, job_id)
        if app:
            if message_type == "linkedin":
                app.linkedin_message = message
            elif message_type == "email":
                app.email_message = message
            else:
                app.recruiter_message = message
            await self.session.flush()
        return message

    async def _write_cover_letter(
        self,
        *,
        name: str,
        role: str,
        company: str,
        resume_text: str,
        jd: str,
        tone: str,
    ) -> str:
        if self.ai.available:
            result = await self.ai.chat(
                system=(
                    f"Write a personalized cover letter. Tone: {tone}. "
                    "Do not fabricate experience. Keep under 400 words."
                ),
                user=(
                    f"Candidate: {name}\nRole: {role}\nCompany: {company}\n"
                    f"JD:\n{jd[:4000]}\n\nResume highlights:\n{resume_text[:4000]}"
                ),
                temperature=0.5,
            )
            if result:
                return result
        return (
            f"Dear Hiring Manager,\n\n"
            f"I am writing to express my interest in the {role} position at {company}. "
            f"With my background outlined in my resume, I believe I can contribute meaningfully "
            f"to your team.\n\n"
            f"I would welcome the opportunity to discuss how my skills align with your needs.\n\n"
            f"Sincerely,\n{name}"
        )

    async def _write_message(self, *, instruction: str, name: str, role: str, company: str) -> str:
        if self.ai.available:
            result = await self.ai.chat(
                system=instruction,
                user=f"Candidate: {name}; Role: {role}; Company: {company}",
                temperature=0.5,
            )
            if result:
                return result
        return (
            f"Hi — I'm {name}, interested in the {role} role at {company}. "
            f"Would love to connect and share how I can help. Thanks!"
        )
