"""Orchestrates multi-portal search, parse, and persist."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from models.job import JobSource
from repositories.job_repo import JobRepository, JobSourceRepository
from schemas.job import JobOut, JobSearchRequest
from services.job_parser import JobParserService
from services.job_search import PORTAL_REGISTRY, get_portal
from utils.logging import get_logger

logger = get_logger(__name__)


class JobSearchService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.jobs = JobRepository(session)
        self.sources = JobSourceRepository(session)
        self.parser = JobParserService()

    async def ensure_default_sources(self) -> None:
        for name, cls in PORTAL_REGISTRY.items():
            existing = await self.sources.get_by_name(name)
            if not existing:
                portal = cls()
                await self.sources.add(
                    JobSource(
                        name=portal.name,
                        display_name=portal.display_name,
                        base_url=portal.base_url,
                        is_enabled=True,
                    )
                )

    async def search(self, request: JobSearchRequest, user_id: Optional[UUID] = None) -> list[JobOut]:
        await self.ensure_default_sources()
        source_names = request.sources or list(PORTAL_REGISTRY.keys())
        collected: list[JobOut] = []

        for name in source_names:
            name = name.lower()
            if name not in PORTAL_REGISTRY:
                logger.warning("unknown_portal", name=name)
                continue
            source = await self.sources.get_by_name(name)
            if not source or not source.is_enabled:
                continue

            portal = get_portal(name)
            try:
                listings = await portal.search(request)
            except Exception as exc:  # noqa: BLE001 — isolate portal failures
                logger.error("portal_search_failed", portal=name, error=str(exc))
                continue

            for listing in listings[: request.max_results_per_source]:
                parsed = await self.parser.parse(
                    listing.description or "",
                    metadata={
                        "title": listing.title,
                        "company": listing.company,
                        "location": listing.location,
                        "salary_raw": listing.salary_raw,
                        "experience_raw": listing.experience_raw,
                        "work_mode": listing.work_mode,
                    },
                )
                job = await self.jobs.upsert_from_search(
                    source=source,
                    external_id=listing.external_id,
                    defaults={
                        "title": listing.title or parsed["role"],
                        "company": listing.company or parsed["company"],
                        "location": listing.location or parsed.get("location"),
                        "work_mode": listing.work_mode or parsed.get("work_mode"),
                        "salary_raw": listing.salary_raw or parsed.get("salary_raw"),
                        "salary_min": parsed.get("salary_min"),
                        "salary_max": parsed.get("salary_max"),
                        "experience_raw": listing.experience_raw or parsed.get("experience_raw"),
                        "experience_min": parsed.get("experience_min"),
                        "experience_max": parsed.get("experience_max"),
                        "description": listing.description,
                        "responsibilities": parsed.get("responsibilities"),
                        "required_skills": parsed.get("required_skills"),
                        "apply_url": listing.apply_url,
                        "job_url": listing.job_url,
                        "is_easy_apply": listing.is_easy_apply,
                        "posted_at": listing.posted_at,
                        "parsed_data": parsed,
                        "raw_payload": listing.raw_payload,
                        "is_active": True,
                    },
                )
                collected.append(
                    JobOut(
                        id=job.id,
                        title=job.title,
                        company=job.company,
                        location=job.location,
                        work_mode=job.work_mode,
                        salary_min=job.salary_min,
                        salary_max=job.salary_max,
                        salary_raw=job.salary_raw,
                        experience_min=job.experience_min,
                        experience_max=job.experience_max,
                        experience_raw=job.experience_raw,
                        description=job.description,
                        responsibilities=job.responsibilities,
                        required_skills=job.required_skills,
                        preferred_skills=job.preferred_skills,
                        apply_url=job.apply_url,
                        job_url=job.job_url,
                        is_easy_apply=job.is_easy_apply,
                        match_score=job.match_score,
                        posted_at=job.posted_at,
                        created_at=job.created_at,
                        source_name=name,
                    )
                )

            source.last_searched_at = datetime.now(timezone.utc)
            await self.session.flush()

        logger.info("job_search_complete", count=len(collected), user_id=str(user_id) if user_id else None)
        return collected
