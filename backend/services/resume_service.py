"""Resume upload, AI optimization, JD-targeted generation, and PDF export."""

from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Optional
from uuid import UUID

from pypdf import PdfReader
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from sqlalchemy.ext.asyncio import AsyncSession

from models.base import ApplicationStatus
from models.resume import Resume
from repositories.application_repo import ApplicationRepository
from repositories.job_repo import JobRepository
from repositories.resume_repo import ResumeRepository
from services.ai_client import AIClient, get_ai_client
from utils.config import get_settings
from utils.exceptions import NotFoundError, ValidationError
from utils.logging import get_logger

logger = get_logger(__name__)


class ResumeService:
    def __init__(self, session: AsyncSession, ai: Optional[AIClient] = None) -> None:
        self.session = session
        self.ai = ai or get_ai_client()
        self.resumes = ResumeRepository(session)
        self.jobs = JobRepository(session)
        self.applications = ApplicationRepository(session)
        settings = get_settings()
        self.resume_dir = Path(settings.resume_dir)
        self.resume_dir.mkdir(parents=True, exist_ok=True)

    async def upload(
        self,
        user_id: UUID,
        *,
        filename: str,
        content: bytes,
        title: Optional[str] = None,
        set_primary: bool = False,
    ) -> Resume:
        ext = Path(filename).suffix.lower()
        if ext not in {".pdf", ".docx", ".txt"}:
            raise ValidationError("Only PDF, DOCX, or TXT resumes are supported")

        settings = get_settings()
        max_bytes = settings.max_upload_size_mb * 1024 * 1024
        if len(content) > max_bytes:
            raise ValidationError(f"File exceeds {settings.max_upload_size_mb}MB limit")

        stored_name = f"{user_id}_{uuid.uuid4().hex}{ext}"
        path = self.resume_dir / stored_name
        path.write_bytes(content)

        text = self._extract_text(path, ext)
        if set_primary:
            await self.resumes.clear_primary(user_id)

        resume = Resume(
            user_id=user_id,
            title=title or Path(filename).stem,
            file_path=str(path),
            file_name=filename,
            content_text=text,
            is_primary=set_primary or (await self.resumes.get_primary(user_id)) is None,
            is_ai_generated=False,
        )
        resume = await self.resumes.add(resume)
        await self.resumes.add_version(
            resume,
            content_text=text,
            structured_content=None,
            file_path=str(path),
            change_summary="Initial upload",
            created_by="user",
        )
        logger.info("resume_uploaded", resume_id=str(resume.id))
        return resume

    async def generate_for_job(
        self,
        user_id: UUID,
        job_id: UUID,
        base_resume_id: Optional[UUID] = None,
        emphasis: Optional[list[str]] = None,
    ) -> Resume:
        job = await self.jobs.get_by_id(job_id)
        if not job:
            raise NotFoundError("Job not found")

        base = None
        if base_resume_id:
            base = await self.resumes.get_by_id(base_resume_id)
        if not base:
            base = await self.resumes.get_primary(user_id)
        if not base or not base.content_text:
            raise ValidationError("Upload a base resume before generating a tailored version")

        tailored = await self._tailor_text(
            base.content_text,
            job_description=job.description or job.title,
            company=job.company,
            role=job.title,
            emphasis=emphasis or job.required_skills or [],
        )

        pdf_path = self.resume_dir / f"{user_id}_{job_id}_tailored.pdf"
        self._write_pdf(pdf_path, title=f"{job.title} — {job.company}", body=tailored)

        resume = Resume(
            user_id=user_id,
            title=f"{job.title} @ {job.company}",
            file_path=str(pdf_path),
            file_name=pdf_path.name,
            content_text=tailored,
            is_primary=False,
            is_ai_generated=True,
            target_job_id=job_id,
        )
        resume = await self.resumes.add(resume)
        await self.resumes.add_version(
            resume,
            content_text=tailored,
            structured_content={"job_id": str(job_id), "emphasis": emphasis},
            file_path=str(pdf_path),
            change_summary=f"AI tailored for {job.title}",
            created_by="ai",
        )

        app = await self.applications.get_for_user_job(user_id, job_id)
        if app:
            app.resume_id = resume.id
            app.status = ApplicationStatus.RESUME_GENERATED.value
            await self.session.flush()

        return resume

    async def optimize(
        self,
        user_id: UUID,
        resume_id: UUID,
        job_description: Optional[str] = None,
        instructions: Optional[str] = None,
    ) -> Resume:
        resume = await self.resumes.get_by_id(resume_id)
        if not resume or resume.user_id != user_id:
            raise NotFoundError("Resume not found")

        optimized = await self._optimize_text(
            resume.content_text or "",
            job_description=job_description,
            instructions=instructions,
        )
        resume.content_text = optimized
        if resume.file_path and resume.file_path.endswith(".pdf"):
            self._write_pdf(Path(resume.file_path), title=resume.title, body=optimized)

        # Ensure versions relationship is loaded
        resumes = await self.resumes.list_for_user(user_id)
        resume = next(r for r in resumes if r.id == resume_id)
        await self.resumes.add_version(
            resume,
            content_text=optimized,
            structured_content=None,
            file_path=resume.file_path,
            change_summary=instructions or "AI optimization",
            created_by="ai",
        )
        await self.session.flush()
        return resume

    async def _tailor_text(
        self,
        base: str,
        *,
        job_description: str,
        company: str,
        role: str,
        emphasis: list[str],
    ) -> str:
        if self.ai.available:
            result = await self.ai.chat(
                system=(
                    "You are an expert resume writer. Rewrite the resume to align with the target "
                    "role without fabricating experience. Keep truthful, quantified bullets. "
                    "Output plain text suitable for PDF rendering."
                ),
                user=(
                    f"ROLE: {role}\nCOMPANY: {company}\nEMPHASIS: {emphasis}\n\n"
                    f"JD:\n{job_description[:6000]}\n\nRESUME:\n{base[:8000]}"
                ),
                temperature=0.4,
            )
            if result:
                return result
        # Fallback: prepend targeting header
        skills = ", ".join(emphasis[:12]) if emphasis else "relevant skills"
        return (
            f"TARGET ROLE: {role} at {company}\n"
            f"KEY ALIGNMENT: {skills}\n\n"
            f"{base}"
        )

    async def _optimize_text(
        self, text: str, job_description: Optional[str], instructions: Optional[str]
    ) -> str:
        if self.ai.available:
            result = await self.ai.chat(
                system="Optimize the resume for clarity, impact, and ATS keywords. Do not invent facts.",
                user=(
                    f"INSTRUCTIONS: {instructions or 'General polish'}\n"
                    f"JD: {job_description or 'N/A'}\n\nRESUME:\n{text[:8000]}"
                ),
            )
            if result:
                return result
        return text + "\n\n[Optimized locally — enable OpenAI for AI rewrite]"

    @staticmethod
    def _extract_text(path: Path, ext: str) -> str:
        if ext == ".txt":
            return path.read_text(encoding="utf-8", errors="ignore")
        if ext == ".pdf":
            reader = PdfReader(str(path))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        if ext == ".docx":
            try:
                from docx import Document

                doc = Document(str(path))
                return "\n".join(p.text for p in doc.paragraphs)
            except Exception:
                return ""
        return ""

    @staticmethod
    def _write_pdf(path: Path, title: str, body: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        doc = SimpleDocTemplate(str(path), pagesize=letter)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle("TitleCustom", parent=styles["Heading1"], spaceAfter=12)
        body_style = ParagraphStyle("BodyCustom", parent=styles["Normal"], leading=14, spaceAfter=6)
        story = [Paragraph(title.replace("\n", "<br/>"), title_style), Spacer(1, 8)]
        for para in body.split("\n"):
            safe = para.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            story.append(Paragraph(safe or "&nbsp;", body_style))
        doc.build(story)

    def get_pdf_path(self, resume: Resume) -> Path:
        if not resume.file_path or not os.path.exists(resume.file_path):
            raise NotFoundError("Resume PDF not found")
        return Path(resume.file_path)
