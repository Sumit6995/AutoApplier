"""Job search, list, and match routes."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from api.deps import CurrentUser, DbSession
from schemas.job import JobListResponse, JobMatchRequest, JobOut, JobSearchRequest, MatchResult
from services.job_search_service import JobSearchService
from services.matching_service import MatchingService
from utils.exceptions import AppError

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=JobListResponse)
async def list_jobs(
    user: CurrentUser,
    db: DbSession,
    q: str | None = None,
    location: str | None = None,
    work_mode: str | None = None,
    min_score: float | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    from repositories.job_repo import JobRepository

    items, total = await JobRepository(db).search(
        q=q, location=location, work_mode=work_mode, min_score=min_score, page=page, page_size=page_size
    )
    out = [
        JobOut(
            id=j.id,
            title=j.title,
            company=j.company,
            location=j.location,
            work_mode=j.work_mode,
            salary_min=j.salary_min,
            salary_max=j.salary_max,
            salary_raw=j.salary_raw,
            experience_min=j.experience_min,
            experience_max=j.experience_max,
            experience_raw=j.experience_raw,
            description=j.description,
            responsibilities=j.responsibilities,
            required_skills=j.required_skills,
            preferred_skills=j.preferred_skills,
            apply_url=j.apply_url,
            job_url=j.job_url,
            is_easy_apply=j.is_easy_apply,
            match_score=j.match_score,
            posted_at=j.posted_at,
            created_at=j.created_at,
            source_name=j.source.name if j.source else None,
        )
        for j in items
    ]
    return JobListResponse(items=out, total=total, page=page, page_size=page_size)


@router.post("/search", response_model=list[JobOut])
async def search_jobs(payload: JobSearchRequest, user: CurrentUser, db: DbSession):
    return await JobSearchService(db).search(payload, user_id=user.id)


@router.post("/match", response_model=MatchResult)
async def match_job(payload: JobMatchRequest, user: CurrentUser, db: DbSession):
    try:
        return await MatchingService(db).match(user.id, payload.job_id, payload.resume_id)
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/{job_id}", response_model=JobOut)
async def get_job(job_id: UUID, user: CurrentUser, db: DbSession):
    from repositories.job_repo import JobRepository

    job = await JobRepository(db).get_by_id(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobOut(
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
    )
