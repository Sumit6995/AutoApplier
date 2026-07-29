"""Job description parsing helpers."""

from __future__ import annotations

import re
from typing import Any, Optional

from services.ai_client import AIClient, get_ai_client
from utils.logging import get_logger

logger = get_logger(__name__)

SKILL_HINTS = [
    "python", "java", "javascript", "typescript", "react", "node", "fastapi",
    "django", "flask", "sql", "postgresql", "mongodb", "aws", "azure", "gcp",
    "docker", "kubernetes", "langchain", "openai", "machine learning", "ml",
    "data science", "spark", "airflow", "redis", "kafka", "graphql", "rest",
]


class JobParserService:
    """Extract structured fields from raw job listing text/HTML snippets."""

    def __init__(self, ai: Optional[AIClient] = None) -> None:
        self.ai = ai or get_ai_client()

    async def parse(self, raw_text: str, metadata: Optional[dict] = None) -> dict[str, Any]:
        metadata = metadata or {}
        if self.ai.available and raw_text:
            parsed = await self.ai.chat_json(
                system=(
                    "You are a job description parser. Extract structured JSON with keys: "
                    "company, role, location, salary_raw, experience_raw, skills (list), "
                    "responsibilities (string), work_mode (remote|hybrid|onsite|unknown). "
                    "Do not invent facts not present in the text."
                ),
                user=raw_text[:12000],
            )
            if parsed:
                return self._normalize(parsed, metadata)

        return self._heuristic_parse(raw_text, metadata)

    def _normalize(self, parsed: dict[str, Any], metadata: dict) -> dict[str, Any]:
        skills = parsed.get("skills") or []
        if isinstance(skills, str):
            skills = [s.strip() for s in skills.split(",") if s.strip()]
        return {
            "company": parsed.get("company") or metadata.get("company") or "Unknown",
            "role": parsed.get("role") or metadata.get("title") or "Unknown Role",
            "location": parsed.get("location") or metadata.get("location"),
            "salary_raw": parsed.get("salary_raw") or metadata.get("salary_raw"),
            "experience_raw": parsed.get("experience_raw") or metadata.get("experience_raw"),
            "required_skills": skills,
            "responsibilities": parsed.get("responsibilities"),
            "work_mode": parsed.get("work_mode") or metadata.get("work_mode"),
            "salary_min": self._parse_salary_min(parsed.get("salary_raw") or ""),
            "salary_max": self._parse_salary_max(parsed.get("salary_raw") or ""),
            "experience_min": self._parse_exp_min(parsed.get("experience_raw") or ""),
            "experience_max": self._parse_exp_max(parsed.get("experience_raw") or ""),
        }

    def _heuristic_parse(self, raw_text: str, metadata: dict) -> dict[str, Any]:
        text_lower = (raw_text or "").lower()
        skills = [s for s in SKILL_HINTS if s in text_lower]
        work_mode = metadata.get("work_mode")
        if not work_mode:
            if "remote" in text_lower:
                work_mode = "remote"
            elif "hybrid" in text_lower:
                work_mode = "hybrid"
            elif "work from office" in text_lower or "onsite" in text_lower or "on-site" in text_lower:
                work_mode = "onsite"

        salary_raw = metadata.get("salary_raw") or self._find_salary(raw_text)
        experience_raw = metadata.get("experience_raw") or self._find_experience(raw_text)

        return {
            "company": metadata.get("company") or "Unknown",
            "role": metadata.get("title") or "Unknown Role",
            "location": metadata.get("location"),
            "salary_raw": salary_raw,
            "experience_raw": experience_raw,
            "required_skills": skills,
            "responsibilities": raw_text[:2000] if raw_text else None,
            "work_mode": work_mode,
            "salary_min": self._parse_salary_min(salary_raw or ""),
            "salary_max": self._parse_salary_max(salary_raw or ""),
            "experience_min": self._parse_exp_min(experience_raw or ""),
            "experience_max": self._parse_exp_max(experience_raw or ""),
        }

    @staticmethod
    def _find_salary(text: str) -> Optional[str]:
        if not text:
            return None
        m = re.search(r"(₹|Rs\.?|INR|USD|\$)\s?[\d,.]+\s*(?:-|to|–)\s*[\d,.]+(?:\s*(?:LPA|lakh|L|K|k))?", text, re.I)
        return m.group(0) if m else None

    @staticmethod
    def _find_experience(text: str) -> Optional[str]:
        if not text:
            return None
        m = re.search(r"(\d+)\s*(?:\+|to|-|–)\s*(\d+)?\s*years?", text, re.I)
        return m.group(0) if m else None

    @staticmethod
    def _parse_salary_min(raw: str) -> Optional[float]:
        nums = re.findall(r"[\d.]+", raw.replace(",", ""))
        return float(nums[0]) if nums else None

    @staticmethod
    def _parse_salary_max(raw: str) -> Optional[float]:
        nums = re.findall(r"[\d.]+", raw.replace(",", ""))
        return float(nums[1]) if len(nums) > 1 else (float(nums[0]) if nums else None)

    @staticmethod
    def _parse_exp_min(raw: str) -> Optional[float]:
        nums = re.findall(r"\d+", raw)
        return float(nums[0]) if nums else None

    @staticmethod
    def _parse_exp_max(raw: str) -> Optional[float]:
        nums = re.findall(r"\d+", raw)
        return float(nums[1]) if len(nums) > 1 else (float(nums[0]) if nums else None)
