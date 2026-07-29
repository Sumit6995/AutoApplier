"""AI resume ↔ job matching service."""

from __future__ import annotations

from typing import Any, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from models.application import Application
from models.base import ApplicationStatus
from repositories.application_repo import ApplicationRepository
from repositories.job_repo import JobRepository
from repositories.resume_repo import ResumeRepository
from schemas.job import MatchResult
from services.ai_client import AIClient, get_ai_client
from utils.exceptions import NotFoundError
from utils.logging import get_logger

logger = get_logger(__name__)


class MatchingService:
    def __init__(self, session: AsyncSession, ai: Optional[AIClient] = None) -> None:
        self.session = session
        self.ai = ai or get_ai_client()
        self.jobs = JobRepository(session)
        self.resumes = ResumeRepository(session)
        self.applications = ApplicationRepository(session)

    async def match(
        self,
        user_id: UUID,
        job_id: UUID,
        resume_id: Optional[UUID] = None,
    ) -> MatchResult:
        job = await self.jobs.get_by_id(job_id)
        if not job:
            raise NotFoundError("Job not found")

        resume = None
        if resume_id:
            resume = await self.resumes.get_by_id(resume_id)
        if not resume:
            resume = await self.resumes.get_primary(user_id)

        resume_text = (resume.content_text if resume else "") or ""
        job_text = "\n".join(
            filter(
                None,
                [
                    job.title,
                    job.company,
                    job.description,
                    job.responsibilities,
                    ", ".join(job.required_skills or []),
                ],
            )
        )

        result = await self._ai_match(resume_text, job_text, job.required_skills or [])
        if not result:
            result = self._heuristic_match(resume_text, job.required_skills or [])

        job.match_score = result["match_score"]
        await self.session.flush()

        app = await self.applications.get_for_user_job(user_id, job_id)
        if not app:
            app = Application(
                user_id=user_id,
                job_id=job_id,
                resume_id=resume.id if resume else None,
                status=ApplicationStatus.MATCHED.value,
            )
            app = await self.applications.add(app)

        app.match_score = result["match_score"]
        app.missing_skills = result["missing_skills"]
        app.pros = result["pros"]
        app.cons = result["cons"]
        app.recommendation = result["recommendation"]
        app.skill_gap_analysis = result.get("skill_gap_analysis")
        app.status = ApplicationStatus.MATCHED.value
        await self.session.flush()

        logger.info("job_matched", job_id=str(job_id), score=result["match_score"])
        return MatchResult(job_id=job_id, **result)

    async def _ai_match(
        self, resume_text: str, job_text: str, required_skills: list[str]
    ) -> dict[str, Any]:
        if not self.ai.available:
            return {}
        data = await self.ai.chat_json(
            system=(
                "You are an expert technical recruiter. Compare a resume to a job description. "
                "Return JSON with: match_score (0-100 number), missing_skills (list of strings), "
                "pros (list), cons (list), recommendation (string: Apply / Maybe / Skip with reason), "
                "skill_gap_analysis (object with matched_skills, missing_skills, learning_path)."
            ),
            user=f"RESUME:\n{resume_text[:8000]}\n\nJOB:\n{job_text[:8000]}\n\nREQUIRED:{required_skills}",
        )
        if not data or "match_score" not in data:
            return {}
        score = float(data.get("match_score", 0))
        score = max(0.0, min(100.0, score))
        return {
            "match_score": score,
            "missing_skills": data.get("missing_skills") or [],
            "pros": data.get("pros") or [],
            "cons": data.get("cons") or [],
            "recommendation": data.get("recommendation") or "Review manually",
            "skill_gap_analysis": data.get("skill_gap_analysis"),
        }

    def _heuristic_match(self, resume_text: str, required_skills: list[str]) -> dict[str, Any]:
        resume_lower = resume_text.lower()
        required = [s for s in required_skills if s]
        if not required:
            # Keyword overlap from common tokens
            tokens = set(w for w in resume_lower.split() if len(w) > 3)
            job_hint_score = 55.0 if tokens else 40.0
            return {
                "match_score": job_hint_score,
                "missing_skills": [],
                "pros": ["Baseline heuristic match (enable OpenAI for deeper analysis)"],
                "cons": ["No required skills listed on job"],
                "recommendation": "Maybe — enable AI matching for better signal",
                "skill_gap_analysis": {"matched_skills": [], "missing_skills": [], "learning_path": []},
            }

        matched = [s for s in required if s.lower() in resume_lower]
        missing = [s for s in required if s.lower() not in resume_lower]
        score = round(100.0 * len(matched) / len(required), 1)
        recommendation = "Apply" if score >= 70 else ("Maybe" if score >= 45 else "Skip")
        return {
            "match_score": score,
            "missing_skills": missing,
            "pros": [f"Matched skill: {s}" for s in matched[:5]] or ["Partial overlap"],
            "cons": [f"Missing skill: {s}" for s in missing[:5]] or [],
            "recommendation": f"{recommendation} — heuristic skill overlap {score}%",
            "skill_gap_analysis": {
                "matched_skills": matched,
                "missing_skills": missing,
                "learning_path": [f"Study {s}" for s in missing[:5]],
            },
        }
