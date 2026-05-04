"""Azure OpenAI provider — uses standard OpenAI client
with base_url (Azure AI Foundry style)."""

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


class AzureOpenAIProvider(BaseProvider):
    def __init__(self, api_key: str, endpoint: str, deployment: str) -> None:
        if not _AVAILABLE:
            raise RuntimeError("openai package not installed (needed for Azure OpenAI)")
        self._client = AsyncOpenAI(
            api_key=api_key,
            base_url=endpoint,
        )
        self._deployment = deployment

    @property
    def name(self) -> str:
        return "azure_openai"

    async def chat(self, messages: list[dict[str, str]], **_kwargs: Any) -> str:
        response = await self._client.chat.completions.create(
            model=self._deployment,
            messages=messages,  # type: ignore[arg-type]
            max_completion_tokens=2048,
        )
        return response.choices[0].message.content or ""
