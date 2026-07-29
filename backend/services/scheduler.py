"""APScheduler jobs for periodic search, analysis, and follow-ups."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from database.session import AsyncSessionLocal
from models.base import NotificationChannel, NotificationType
from repositories.application_repo import ApplicationRepository
from repositories.user_repo import UserRepository
from schemas.job import JobSearchRequest
from services.job_search_service import JobSearchService
from services.matching_service import MatchingService
from services.notification_service import NotificationService
from utils.config import get_settings
from utils.logging import get_logger

logger = get_logger(__name__)

_scheduler: Optional[AsyncIOScheduler] = None


async def _run_user_search(user_id, interval_minutes: int) -> None:
    async with AsyncSessionLocal() as session:
        users = UserRepository(session)
        user = await users.get_with_skills(user_id)
        if not user or not user.auto_search_enabled:
            return
        keywords = (user.preferred_job_titles or ["software engineer"])[0]
        location = (user.preferred_locations or [None])[0]
        search = JobSearchService(session)
        matching = MatchingService(session)
        notifications = NotificationService(session)

        jobs = await search.search(
            JobSearchRequest(keywords=keywords, location=location),
            user_id=user.id,
        )
        for job in jobs[:5]:
            try:
                result = await matching.match(user.id, job.id)
                if result.match_score >= 70:
                    await notifications.notify_matching_job(
                        user.id, job.title, job.company, result.match_score
                    )
            except Exception as exc:  # noqa: BLE001
                logger.warning("scheduled_match_failed", error=str(exc))
        await session.commit()
        logger.info(
            "scheduled_search_done",
            user_id=str(user_id),
            jobs=len(jobs),
            interval=interval_minutes,
        )


async def _follow_up_reminders() -> None:
    async with AsyncSessionLocal() as session:
        apps = ApplicationRepository(session)
        notifications = NotificationService(session)
        due = await apps.due_follow_ups()
        for app in due:
            await notifications.notify(
                user_id=app.user_id,
                channel=NotificationChannel.IN_APP.value,
                notification_type=NotificationType.FOLLOW_UP.value,
                title="Follow-up reminder",
                body=f"Consider following up on application {app.id}",
                payload={"application_id": str(app.id)},
            )
            app.follow_up_sent = True
        await session.commit()
        logger.info("follow_ups_processed", count=len(due))


async def _tick_all_users() -> None:
    """Every 15 minutes, run searches for users whose interval is due."""
    settings = get_settings()
    if not settings.scheduler_enabled:
        return
    now = datetime.now(timezone.utc)
    async with AsyncSessionLocal() as session:
        users = await UserRepository(session).list_auto_search_users()
    for user in users:
        # Fire based on interval alignment
        minute = now.minute
        interval = user.search_interval_minutes or 30
        if interval == 15 or (interval == 30 and minute % 30 == 0) or (interval == 60 and minute == 0):
            try:
                await _run_user_search(user.id, interval)
            except Exception as exc:  # noqa: BLE001
                logger.error("user_search_tick_failed", user_id=str(user.id), error=str(exc))


def start_scheduler() -> AsyncIOScheduler:
    global _scheduler
    if _scheduler and _scheduler.running:
        return _scheduler
    settings = get_settings()
    _scheduler = AsyncIOScheduler(timezone="UTC")
    if settings.scheduler_enabled:
        _scheduler.add_job(
            _tick_all_users,
            IntervalTrigger(minutes=15),
            id="job_search_tick",
            replace_existing=True,
        )
        _scheduler.add_job(
            _follow_up_reminders,
            IntervalTrigger(hours=6),
            id="follow_up_tick",
            replace_existing=True,
        )
        _scheduler.start()
        logger.info("scheduler_started")
    return _scheduler


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("scheduler_stopped")
    _scheduler = None
