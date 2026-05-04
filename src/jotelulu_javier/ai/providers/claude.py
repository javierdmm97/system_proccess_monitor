"""Anthropic Claude provider."""

import logging
from typing import Any

from jotelulu_javier.ai.providers.base import BaseProvider

logger = logging.getLogger(__name__)

try:
    import anthropic

    _AVAILABLE = True
except ImportError:
    _AVAILABLE = False


def is_available() -> bool:
    return _AVAILABLE


class ClaudeProvider(BaseProvider):
    def __init__(
        self, api_key: str, model: str = "claude-haiku-4-5-20251001"
    ) -> None:
        if not _AVAILABLE:
            raise RuntimeError("anthropic package not installed")
        self._client = anthropic.AsyncAnthropic(api_key=api_key)
        self._model = model

    @property
    def name(self) -> str:
        return "claude"

    async def chat(
        self, messages: list[dict[str, str]], **_kwargs: Any
    ) -> str:
        system_msgs = [m["content"] for m in messages if m["role"] == "system"]
        chat_msgs = [m for m in messages if m["role"] != "system"]
        system_text = "\n\n".join(system_msgs) if system_msgs else None

        create_params: dict[str, Any] = {
            "model": self._model,
            "max_tokens": 2048,
            "messages": chat_msgs,  # type: ignore[arg-type]
        }
        if system_text:
            create_params["system"] = system_text

        response = await self._client.messages.create(
            **create_params  # type: ignore[arg-type]
        )
        first_block = response.content[0]
        return str(getattr(first_block, "text", ""))
