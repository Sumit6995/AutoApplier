"""OpenAI client wrapper with graceful fallbacks for offline/dev mode."""

from __future__ import annotations

import json
from typing import Any, Optional

from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from utils.config import get_settings
from utils.logging import get_logger

logger = get_logger(__name__)


class AIClient:
    """Thin async OpenAI wrapper used by matching, resume, and cover-letter services."""

    def __init__(self) -> None:
        settings = get_settings()
        self.model = settings.openai_model
        self._api_key = settings.openai_api_key
        self._client: Optional[AsyncOpenAI] = None
        if self._api_key and self._api_key.startswith("sk-"):
            self._client = AsyncOpenAI(api_key=self._api_key)

    @property
    def available(self) -> bool:
        return self._client is not None

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    async def chat(
        self,
        system: str,
        user: str,
        *,
        temperature: float = 0.3,
        response_json: bool = False,
    ) -> str:
        if not self._client:
            logger.warning("openai_unavailable", msg="Using heuristic fallback")
            return ""

        kwargs: dict[str, Any] = {
            "model": self.model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        if response_json:
            kwargs["response_format"] = {"type": "json_object"}

        response = await self._client.chat.completions.create(**kwargs)
        return response.choices[0].message.content or ""

    async def chat_json(self, system: str, user: str, temperature: float = 0.2) -> dict[str, Any]:
        raw = await self.chat(system, user, temperature=temperature, response_json=True)
        if not raw:
            return {}
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            logger.error("invalid_ai_json", raw=raw[:500])
            return {}


# Singleton for DI
_ai_client: Optional[AIClient] = None


def get_ai_client() -> AIClient:
    global _ai_client
    if _ai_client is None:
        _ai_client = AIClient()
    return _ai_client
