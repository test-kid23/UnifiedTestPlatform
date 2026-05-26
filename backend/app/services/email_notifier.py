"""Email notification service — sends execution result notifications."""

from __future__ import annotations

import smtplib
from email.mime.text import MIMEText

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class EmailNotifier:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._enabled = bool(
            self.settings.smtp_host and self.settings.smtp_user
        )

    @property
    def enabled(self) -> bool:
        return self._enabled

    async def send_execution_result(
        self,
        to_email: str,
        plan_name: str,
        execution_id: int,
        passed: int,
        total: int,
        duration_ms: int,
    ) -> None:
        if not self._enabled:
            logger.info("email_skipped", reason="smtp not configured")
            return

        subject = (
            f"[UTP] Plan \"{plan_name}\" — {passed}/{total} passed"
            if passed == total
            else f"[UTP] Plan \"{plan_name}\" — {passed}/{total} passed ({total - passed} failed)"
        )

        body = (
            f"Test Plan: {plan_name}\n"
            f"Execution ID: {execution_id}\n"
            f"Result: {passed}/{total} passed\n"
            f"Duration: {duration_ms}ms ({duration_ms / 1000:.1f}s)\n"
            f"\nThis is an automated notification from Unified Test Platform.\n"
        )

        try:
            msg = MIMEText(body)
            msg["Subject"] = subject
            msg["From"] = self.settings.smtp_from
            msg["To"] = to_email

            # smtplib is synchronous — run in a thread via asyncio
            import asyncio
            await asyncio.to_thread(
                self._send_sync, to_email, msg.as_string()
            )
            logger.info("email_sent", to=to_email, subject=subject)
        except Exception as e:
            logger.error("email_failed", error=str(e))

    def _send_sync(self, to: str, message: str) -> None:
        with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port) as server:
            server.starttls()
            server.login(self.settings.smtp_user, self.settings.smtp_password)
            server.sendmail(self.settings.smtp_from, [to], message)
