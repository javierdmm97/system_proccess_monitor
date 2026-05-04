"""OpenAI provider (compatible with any OpenAI-API endpoint)."""

import logging
from typing import Any

from jotelulu_javier.ai.providers.base import BaseProvider

logger = logging.getLogger(__name__)

try:
    from openai import AsyncOpenAI

    _AVAILABLE = True
except ImportError:
    _AVAILABLE = False


def is_available() -> bool:
    return _AVAILABLE


class OpenAIProvider(BaseProvider):
    def __init__(self, api_key: str, model: str = "gpt-4o-mini") -> None:
        if not _AVAILABLE:
            raise RuntimeError("openai package not installed")
        self._client = AsyncOpenAI(api_key=api_key)
        self._model = model

    @property
    def name(self) -> str:
        return "openai"

    async def chat(self, messages: list[dict[str, str]], **_kwargs: Any) -> str:
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=messages,  # type: ignore[arg-type]
            max_tokens=2048,
        )
        return response.choices[0].message.content or ""
