"""Dashboard analytics and Excel export."""

from __future__ import annotations

import io
from uuid import UUID

from openpyxl import Workbook
from sqlalchemy.ext.asyncio import AsyncSession

from repositories.application_repo import ApplicationRepository
from repositories.job_repo import JobRepository
from schemas.dashboard import (
    CompanyDistribution,
    DailyApplication,
    DashboardResponse,
    StatusCount,
)


class DashboardService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.applications = ApplicationRepository(session)
        self.jobs = JobRepository(session)

    async def get_dashboard(self, user_id: UUID) -> DashboardResponse:
        counts = await self.applications.count_by_status(user_id)
        applied = counts.get("applied", 0)
        interview = counts.get("interview", 0)
        offer = counts.get("offer", 0)
        rejected = counts.get("rejected", 0)
        saved = counts.get("saved", 0) + counts.get("matched", 0)

        decided = applied + rejected + interview + offer
        success_rate = round(100.0 * (interview + offer) / decided, 1) if decided else 0.0

        per_day = await self.applications.applications_per_day(user_id)
        companies = await self.applications.company_distribution(user_id)
        total_jobs = await self.jobs.count()

        return DashboardResponse(
            total_jobs=total_jobs,
            applied=applied,
            rejected=rejected,
            interview=interview,
            offer=offer,
            saved=saved,
            success_rate=success_rate,
            applications_per_day=[DailyApplication(day=d, count=c) for d, c in per_day],
            company_distribution=[CompanyDistribution(company=n, count=c) for n, c in companies],
            status_breakdown=[StatusCount(status=s, count=c) for s, c in counts.items()],
        )

    async def export_excel(self, user_id: UUID) -> bytes:
        apps = await self.applications.list_for_user(user_id, limit=5000)
        wb = Workbook()
        ws = wb.active
        ws.title = "Applications"
        ws.append(
            [
                "Application ID",
                "Status",
                "Match Score",
                "Company",
                "Title",
                "Location",
                "Applied At",
                "Recommendation",
            ]
        )
        for app in apps:
            job = app.job
            ws.append(
                [
                    str(app.id),
                    app.status,
                    app.match_score,
                    job.company if job else "",
                    job.title if job else "",
                    job.location if job else "",
                    app.applied_at.isoformat() if app.applied_at else "",
                    app.recommendation or "",
                ]
            )
        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()
