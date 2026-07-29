"""Interview preparation and skill-gap helpers (bonus features)."""

from __future__ import annotations

from typing import Any, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from repositories.application_repo import ApplicationRepository
from repositories.job_repo import JobRepository
from repositories.resume_repo import ResumeRepository
from services.ai_client import AIClient, get_ai_client
from utils.exceptions import NotFoundError


class InterviewPrepService:
    def __init__(self, session: AsyncSession, ai: Optional[AIClient] = None) -> None:
        self.session = session
        self.ai = ai or get_ai_client()
        self.jobs = JobRepository(session)
        self.resumes = ResumeRepository(session)
        self.applications = ApplicationRepository(session)

    async def generate(
        self, user_id: UUID, job_id: UUID, resume_id: Optional[UUID] = None, num_questions: int = 10
    ) -> dict[str, Any]:
        job = await self.jobs.get_by_id(job_id)
        if not job:
            raise NotFoundError("Job not found")
        resume = None
        if resume_id:
            resume = await self.resumes.get_by_id(resume_id)
        if not resume:
            resume = await self.resumes.get_primary(user_id)

        if self.ai.available:
            data = await self.ai.chat_json(
                system=(
                    "Generate interview prep JSON with keys: questions (list of "
                    "{question, category, tip}), tips (list of strings)."
                ),
                user=(
                    f"Role: {job.title} at {job.company}\nJD:\n{(job.description or '')[:5000]}\n"
                    f"Resume:\n{(resume.content_text if resume else '')[:4000]}\n"
                    f"Num questions: {num_questions}"
                ),
            )
            if data.get("questions"):
                app = await self.applications.get_for_user_job(user_id, job_id)
                if app:
                    app.interview_prep = data
                    await self.session.flush()
                return data

        # Fallback question bank
        skills = job.required_skills or ["problem solving", "system design"]
        questions = [
            {
                "question": f"Tell me about a project where you used {skills[i % len(skills)]}.",
                "category": "behavioral",
                "tip": "Use STAR format.",
            }
            for i in range(num_questions)
        ]
        tips = [
            "Review the job description and map your stories to each requirement.",
            "Prepare 2–3 questions for the interviewer.",
            "Practice concise answers under 2 minutes.",
        ]
        return {"questions": questions, "tips": tips}
