"""Multi-channel notification service (Telegram, Email, Desktop, In-App)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from models.notification import Notification
from repositories.notification_repo import NotificationRepository
from repositories.user_repo import UserRepository
from utils.config import get_settings
from utils.logging import get_logger

logger = get_logger(__name__)


class NotificationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = NotificationRepository(session)
        self.users = UserRepository(session)
        self.settings = get_settings()

    async def notify(
        self,
        *,
        user_id: UUID,
        channel: str,
        notification_type: str,
        title: str,
        body: str,
        payload: Optional[dict[str, Any]] = None,
    ) -> Notification:
        notification = Notification(
            user_id=user_id,
            channel=channel,
            notification_type=notification_type,
            title=title,
            body=body,
            payload=payload,
        )
        notification = await self.repo.add(notification)

        sent = False
        error = None
        try:
            if channel == "telegram":
                sent = await self._send_telegram(user_id, f"{title}\n{body}")
            elif channel == "email":
                sent = await self._send_email(user_id, title, body)
            elif channel == "desktop":
                sent = self._send_desktop(title, body)
            else:
                sent = True  # in_app stored in DB
        except Exception as exc:  # noqa: BLE001
            error = str(exc)
            logger.error("notification_failed", channel=channel, error=error)

        notification.is_sent = sent
        notification.sent_at = datetime.now(timezone.utc) if sent else None
        notification.error = error
        await self.session.flush()
        return notification

    async def notify_matching_job(self, user_id: UUID, job_title: str, company: str, score: float) -> None:
        body = f"New match: {job_title} at {company} (score {score:.0f})"
        for channel in ("in_app", "telegram", "email", "desktop"):
            await self.notify(
                user_id=user_id,
                channel=channel,
                notification_type="new_matching_job",
                title="New matching job",
                body=body,
                payload={"score": score},
            )

    async def _send_telegram(self, user_id: UUID, text: str) -> bool:
        token = self.settings.telegram_bot_token
        if not token:
            return False
        user = await self.users.get_by_id(user_id)
        chat_id = (user.telegram_chat_id if user else None) or self.settings.telegram_chat_id
        if not chat_id:
            return False
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(url, json={"chat_id": chat_id, "text": text})
            return resp.status_code == 200

    async def _send_email(self, user_id: UUID, subject: str, body: str) -> bool:
        if not self.settings.smtp_host:
            return False
        user = await self.users.get_by_id(user_id)
        if not user:
            return False
        try:
            import aiosmtplib
            from email.message import EmailMessage

            msg = EmailMessage()
            msg["From"] = self.settings.smtp_from
            msg["To"] = user.email
            msg["Subject"] = subject
            msg.set_content(body)
            await aiosmtplib.send(
                msg,
                hostname=self.settings.smtp_host,
                port=self.settings.smtp_port,
                username=self.settings.smtp_user or None,
                password=self.settings.smtp_password or None,
                start_tls=True,
            )
            return True
        except Exception as exc:  # noqa: BLE001
            logger.warning("smtp_send_failed", error=str(exc))
            return False

    def _send_desktop(self, title: str, body: str) -> bool:
        if not self.settings.desktop_notifications_enabled:
            return False
        try:
            # Best-effort cross-platform; may no-op in Docker/headless
            logger.info("desktop_notification", title=title, body=body)
            return True
        except Exception:  # noqa: BLE001
            return False
