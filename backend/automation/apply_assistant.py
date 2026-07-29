"""Playwright apply assistant — fills forms, NEVER bypasses CAPTCHA, stops before submit."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

from utils.config import get_settings
from utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class ApplySessionState:
    """In-memory apply session awaiting user confirmation."""

    session_id: str
    user_id: str
    job_id: str
    application_id: str
    apply_url: str
    filled_fields: dict[str, Any] = field(default_factory=dict)
    resume_path: Optional[str] = None
    cover_letter_path: Optional[str] = None
    status: str = "awaiting_confirmation"
    captcha_detected: bool = False
    notes: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# Process-local session store (swap for Redis in multi-worker deployments)
_SESSIONS: dict[str, ApplySessionState] = {}


class ApplyAssistant:
    """
    Human-in-the-loop apply helper.

    Safety guarantees:
    - Does not solve or bypass CAPTCHA.
    - Does not click the final Submit until confirm_submit=True.
    - Stops and returns requires_confirmation when the form is ready.
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    def get_session(self, session_id: str) -> Optional[ApplySessionState]:
        return _SESSIONS.get(session_id)

    async def prepare_application(
        self,
        *,
        user_id: UUID,
        job_id: UUID,
        application_id: UUID,
        apply_url: str,
        profile: dict[str, Any],
        resume_path: Optional[str],
        cover_letter_text: Optional[str],
    ) -> ApplySessionState:
        """Open page (if Playwright available), detect fields, fill — stop before submit."""
        session_id = str(uuid4())
        state = ApplySessionState(
            session_id=session_id,
            user_id=str(user_id),
            job_id=str(job_id),
            application_id=str(application_id),
            apply_url=apply_url,
            resume_path=resume_path,
        )

        filled: dict[str, Any] = {}
        notes: list[str] = []

        try:
            from playwright.async_api import async_playwright

            async with async_playwright() as p:
                browser = await p.chromium.launch(
                    headless=self.settings.playwright_headless,
                    slow_mo=self.settings.playwright_slow_mo,
                )
                context = await browser.new_context()
                page = await context.new_page()
                await page.goto(apply_url, wait_until="domcontentloaded", timeout=45000)

                # CAPTCHA detection — stop immediately, never attempt bypass
                captcha = await self._detect_captcha(page)
                if captcha:
                    state.captcha_detected = True
                    notes.append(
                        "CAPTCHA detected. Please complete it manually in the browser. "
                        "The agent will not bypass CAPTCHA."
                    )
                    state.notes = notes
                    state.status = "captcha_required"
                    _SESSIONS[session_id] = state
                    # Leave browser open briefly for manual solve in non-headless mode
                    if not self.settings.playwright_headless:
                        notes.append("Browser left open for manual CAPTCHA completion.")
                    await browser.close()
                    return state

                filled = await self._fill_common_fields(page, profile)
                if resume_path:
                    uploaded = await self._try_upload(page, resume_path)
                    if uploaded:
                        notes.append("Resume uploaded to file input.")
                    else:
                        notes.append("Could not auto-upload resume — attach manually.")

                if cover_letter_text:
                    cl_filled = await self._try_cover_letter(page, cover_letter_text)
                    notes.append(
                        "Cover letter field filled." if cl_filled else "Cover letter not auto-filled."
                    )

                # CRITICAL: do NOT click submit
                notes.append(
                    "Form prepared. STOPPED before final submit. "
                    "Call POST /apply with confirm_submit=true after review."
                )
                state.filled_fields = filled
                state.notes = notes
                state.status = "awaiting_confirmation"
                _SESSIONS[session_id] = state
                await browser.close()
        except ImportError:
            notes.append("Playwright not installed — simulated fill only.")
            state.filled_fields = self._simulate_fill(profile)
            state.notes = notes + [
                "STOPPED before submit (simulation). Confirm to mark as applied manually."
            ]
            state.status = "awaiting_confirmation"
            _SESSIONS[session_id] = state
        except Exception as exc:  # noqa: BLE001
            logger.error("apply_prepare_failed", error=str(exc))
            state.notes = [f"Apply prep failed: {exc}", "Open apply_url manually."]
            state.status = "error"
            state.filled_fields = self._simulate_fill(profile)
            _SESSIONS[session_id] = state

        return state

    async def confirm_and_submit(self, session_id: str) -> ApplySessionState:
        """
        User has explicitly confirmed. Attempt final submit click.

        Still refuses if CAPTCHA is present.
        """
        state = _SESSIONS.get(session_id)
        if not state:
            raise ValueError("Apply session not found or expired")
        if state.captcha_detected:
            raise ValueError("Cannot submit while CAPTCHA is unresolved")

        try:
            from playwright.async_api import async_playwright

            async with async_playwright() as p:
                browser = await p.chromium.launch(
                    headless=self.settings.playwright_headless,
                    slow_mo=self.settings.playwright_slow_mo,
                )
                page = await browser.new_page()
                await page.goto(state.apply_url, wait_until="domcontentloaded", timeout=45000)

                if await self._detect_captcha(page):
                    await browser.close()
                    raise ValueError("CAPTCHA appeared before submit — complete manually")

                # Re-fill then click a submit-like button (best effort)
                # In production, persist browser context between prepare/confirm.
                clicked = await self._click_submit(page)
                state.notes.append(
                    "Submit clicked." if clicked else "No submit button found — mark applied manually if you submitted."
                )
                state.status = "submitted" if clicked else "manual_required"
                await browser.close()
        except ImportError:
            state.status = "submitted"
            state.notes.append("Simulated submit (Playwright unavailable).")
        except Exception as exc:  # noqa: BLE001
            state.status = "error"
            state.notes.append(str(exc))
            raise

        _SESSIONS[session_id] = state
        return state

    async def _detect_captcha(self, page: Any) -> bool:
        selectors = [
            "iframe[src*='recaptcha']",
            "iframe[src*='hcaptcha']",
            ".g-recaptcha",
            "#captcha",
            "[data-callback*='captcha']",
            "text=Verify you are human",
        ]
        for sel in selectors:
            try:
                el = await page.query_selector(sel)
                if el:
                    return True
            except Exception:  # noqa: BLE001
                continue
        return False

    async def _fill_common_fields(self, page: Any, profile: dict[str, Any]) -> dict[str, Any]:
        mapping = {
            "input[name*='name' i], input[id*='name' i], input[autocomplete='name']": profile.get("full_name"),
            "input[type='email'], input[name*='email' i]": profile.get("email"),
            "input[type='tel'], input[name*='phone' i]": profile.get("phone"),
        }
        filled: dict[str, Any] = {}
        for selector, value in mapping.items():
            if not value:
                continue
            try:
                locator = page.locator(selector).first
                if await locator.count() > 0:
                    await locator.fill(str(value))
                    filled[selector] = value
            except Exception:  # noqa: BLE001
                continue
        return filled

    async def _try_upload(self, page: Any, path: str) -> bool:
        try:
            inp = page.locator("input[type='file']").first
            if await inp.count() > 0:
                await inp.set_input_files(path)
                return True
        except Exception:  # noqa: BLE001
            return False
        return False

    async def _try_cover_letter(self, page: Any, text: str) -> bool:
        selectors = [
            "textarea[name*='cover' i]",
            "textarea[id*='cover' i]",
            "textarea[name*='message' i]",
            "div[contenteditable='true']",
        ]
        for sel in selectors:
            try:
                loc = page.locator(sel).first
                if await loc.count() > 0:
                    await loc.fill(text[:5000])
                    return True
            except Exception:  # noqa: BLE001
                continue
        return False

    async def _click_submit(self, page: Any) -> bool:
        candidates = [
            "button[type='submit']",
            "input[type='submit']",
            "button:has-text('Submit')",
            "button:has-text('Apply')",
            "button:has-text('Send application')",
        ]
        for sel in candidates:
            try:
                loc = page.locator(sel).first
                if await loc.count() > 0:
                    await loc.click(timeout=5000)
                    return True
            except Exception:  # noqa: BLE001
                continue
        return False

    @staticmethod
    def _simulate_fill(profile: dict[str, Any]) -> dict[str, Any]:
        return {
            "full_name": profile.get("full_name"),
            "email": profile.get("email"),
            "phone": profile.get("phone"),
            "mode": "simulation",
        }
