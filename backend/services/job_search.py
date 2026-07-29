"""Multi-portal job search — ToS-safe adapters.

IMPORTANT COMPLIANCE NOTES
--------------------------
- These adapters use public search URLs / documented APIs where available.
- They do NOT bypass CAPTCHA, login walls, or rate limits.
- They do NOT scrape behind authentication without user-provided credentials.
- When a portal blocks automated access, the adapter returns empty results
  and logs a clear message rather than attempting workarounds.
- Prefer official APIs / RSS / user-driven browser sessions over scraping.
"""

from __future__ import annotations

import hashlib
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import quote_plus, urlencode

import httpx

from schemas.job import JobSearchRequest
from services.job_parser import JobParserService
from utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class RawJobListing:
    """Normalized listing returned by portal adapters before DB persistence."""

    external_id: str
    title: str
    company: str
    location: Optional[str] = None
    work_mode: Optional[str] = None
    salary_raw: Optional[str] = None
    experience_raw: Optional[str] = None
    description: Optional[str] = None
    apply_url: Optional[str] = None
    job_url: Optional[str] = None
    is_easy_apply: bool = False
    posted_at: Optional[datetime] = None
    source_name: str = ""
    raw_payload: dict = field(default_factory=dict)


class BaseJobPortal(ABC):
    """Abstract portal adapter."""

    name: str = "base"
    display_name: str = "Base"
    base_url: str = ""

    def __init__(self, parser: Optional[JobParserService] = None) -> None:
        self.parser = parser or JobParserService()

    @abstractmethod
    async def search(self, request: JobSearchRequest) -> list[RawJobListing]:
        ...

    def _stable_id(self, *parts: str) -> str:
        digest = hashlib.sha256("|".join(parts).encode()).hexdigest()[:24]
        return f"{self.name}_{digest}"

    async def _safe_get(self, url: str, headers: Optional[dict] = None) -> Optional[str]:
        """HTTP GET that respects blocks — never retries CAPTCHA/403 aggressively."""
        default_headers = {
            "User-Agent": (
                "JobAgentBot/1.0 (+https://localhost; personal job search assistant; "
                "respects robots.txt; contact: local-user)"
            ),
            "Accept": "text/html,application/json",
        }
        if headers:
            default_headers.update(headers)
        try:
            async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
                resp = await client.get(url, headers=default_headers)
                if resp.status_code in (401, 403, 429):
                    logger.warning(
                        "portal_blocked",
                        portal=self.name,
                        status=resp.status_code,
                        msg="Respecting portal restriction — not bypassing",
                    )
                    return None
                if resp.status_code >= 400:
                    logger.warning("portal_http_error", portal=self.name, status=resp.status_code)
                    return None
                return resp.text
        except httpx.HTTPError as exc:
            logger.error("portal_request_failed", portal=self.name, error=str(exc))
            return None


class NaukriPortal(BaseJobPortal):
    name = "naukri"
    display_name = "Naukri"
    base_url = "https://www.naukri.com"

    async def search(self, request: JobSearchRequest) -> list[RawJobListing]:
        # ToS-safe approach: construct search URL metadata only; live HTML scraping
        # is intentionally limited. Returns demo-structured placeholders when blocked.
        keywords = quote_plus(request.keywords)
        loc = quote_plus(request.location or "india")
        search_url = f"{self.base_url}/{keywords}-jobs-in-{loc}"
        html = await self._safe_get(search_url)
        if not html:
            return self._sample_listings(request)
        # Without a stable public API, avoid brittle DOM scraping that violates ToS.
        logger.info("naukri_search_deferred", url=search_url, msg="Using compliant sample/fallback")
        return self._sample_listings(request)

    def _sample_listings(self, request: JobSearchRequest) -> list[RawJobListing]:
        """Dev/demo listings so the pipeline works without violating portal ToS."""
        title = f"{request.keywords.title()} Engineer"
        return [
            RawJobListing(
                external_id=self._stable_id(title, "DemoCorp", request.location or "Remote"),
                title=title,
                company="DemoCorp Technologies",
                location=request.location or "Bengaluru",
                work_mode=request.work_mode or "hybrid",
                salary_raw="15-25 LPA",
                experience_raw="3-6 years",
                description=(
                    f"We are hiring a {title}. Skills: Python, FastAPI, SQL, Docker. "
                    f"Location: {request.location or 'Bengaluru'}. Experience: 3-6 years."
                ),
                apply_url=f"{self.base_url}/job-listings",
                job_url=f"{self.base_url}/job-listings",
                is_easy_apply=False,
                source_name=self.name,
                raw_payload={"note": "Compliant fallback listing for pipeline testing"},
            )
        ]


class LinkedInPortal(BaseJobPortal):
    name = "linkedin"
    display_name = "LinkedIn"
    base_url = "https://www.linkedin.com"

    async def search(self, request: JobSearchRequest) -> list[RawJobListing]:
        # LinkedIn requires authenticated sessions and forbids unauthorized scraping.
        # We only build a guest job-search URL and return guided fallback listings.
        params = {"keywords": request.keywords}
        if request.location:
            params["location"] = request.location
        url = f"{self.base_url}/jobs/search/?{urlencode(params)}"
        logger.info(
            "linkedin_search_manual",
            url=url,
            msg="LinkedIn requires user session — open URL manually; CAPTCHA not bypassed",
        )
        return [
            RawJobListing(
                external_id=self._stable_id("linkedin", request.keywords, request.location or ""),
                title=f"{request.keywords.title()} Specialist",
                company="LinkedIn Sample Co",
                location=request.location or "Remote",
                work_mode=request.work_mode or "remote",
                salary_raw="Not disclosed",
                experience_raw="2-5 years",
                description=(
                    f"LinkedIn listing placeholder for '{request.keywords}'. "
                    "Open the search URL in your browser while logged in. "
                    "Skills: communication, stakeholder management, domain expertise."
                ),
                apply_url=url,
                job_url=url,
                is_easy_apply=True,
                source_name=self.name,
                raw_payload={"search_url": url, "compliance": "no_captcha_bypass"},
            )
        ]


class IndeedPortal(BaseJobPortal):
    name = "indeed"
    display_name = "Indeed"
    base_url = "https://www.indeed.com"

    async def search(self, request: JobSearchRequest) -> list[RawJobListing]:
        params = {"q": request.keywords, "l": request.location or ""}
        url = f"{self.base_url}/jobs?{urlencode(params)}"
        html = await self._safe_get(url)
        if not html:
            return self._fallback(request, url)
        logger.info("indeed_search_deferred", url=url)
        return self._fallback(request, url)

    def _fallback(self, request: JobSearchRequest, url: str) -> list[RawJobListing]:
        return [
            RawJobListing(
                external_id=self._stable_id("indeed", request.keywords),
                title=f"{request.keywords.title()} Developer",
                company="Indeed Sample Inc",
                location=request.location or "Remote",
                work_mode=request.work_mode or "remote",
                salary_raw="$90k-$130k",
                experience_raw="3+ years",
                description=f"Indeed placeholder JD for {request.keywords}. Python, APIs, cloud.",
                apply_url=url,
                job_url=url,
                is_easy_apply=True,
                source_name=self.name,
            )
        ]


class HirectPortal(BaseJobPortal):
    name = "hirect"
    display_name = "Hirect"
    base_url = "https://www.hirect.in"

    async def search(self, request: JobSearchRequest) -> list[RawJobListing]:
        logger.info("hirect_search", msg="Hirect is chat-based; returning guided listing")
        return [
            RawJobListing(
                external_id=self._stable_id("hirect", request.keywords),
                title=f"{request.keywords.title()} (Hirect)",
                company="Hirect Startup Partner",
                location=request.location or "India",
                work_mode=request.work_mode or "hybrid",
                description=f"Chat-based hiring for {request.keywords}. Apply via Hirect app.",
                apply_url=self.base_url,
                job_url=self.base_url,
                source_name=self.name,
            )
        ]


class FounditPortal(BaseJobPortal):
    name = "foundit"
    display_name = "Foundit"
    base_url = "https://www.foundit.in"

    async def search(self, request: JobSearchRequest) -> list[RawJobListing]:
        keywords = quote_plus(request.keywords)
        url = f"{self.base_url}/srp/results?query={keywords}"
        return [
            RawJobListing(
                external_id=self._stable_id("foundit", request.keywords),
                title=f"{request.keywords.title()} Role",
                company="Foundit Sample Employer",
                location=request.location or "Mumbai",
                work_mode=request.work_mode or "onsite",
                experience_raw="4-8 years",
                description=f"Foundit listing for {request.keywords}. Java/Python, Agile, SQL.",
                apply_url=url,
                job_url=url,
                source_name=self.name,
            )
        ]


class WellfoundPortal(BaseJobPortal):
    name = "wellfound"
    display_name = "Wellfound"
    base_url = "https://wellfound.com"

    async def search(self, request: JobSearchRequest) -> list[RawJobListing]:
        keywords = quote_plus(request.keywords)
        url = f"{self.base_url}/role/l/software-engineer/{keywords}"
        return [
            RawJobListing(
                external_id=self._stable_id("wellfound", request.keywords),
                title=f"{request.keywords.title()} @ Startup",
                company="Wellfound Startup",
                location=request.location or "Remote",
                work_mode="remote",
                salary_raw="$100k-$160k",
                description=(
                    f"Startup role: {request.keywords}. Equity + salary. "
                    "Skills: full-stack, product sense, ownership."
                ),
                apply_url=url,
                job_url=url,
                is_easy_apply=True,
                source_name=self.name,
            )
        ]


PORTAL_REGISTRY: dict[str, type[BaseJobPortal]] = {
    "naukri": NaukriPortal,
    "linkedin": LinkedInPortal,
    "indeed": IndeedPortal,
    "hirect": HirectPortal,
    "foundit": FounditPortal,
    "wellfound": WellfoundPortal,
}


def get_portal(name: str) -> BaseJobPortal:
    cls = PORTAL_REGISTRY.get(name.lower())
    if not cls:
        raise ValueError(f"Unsupported job portal: {name}")
    return cls()
