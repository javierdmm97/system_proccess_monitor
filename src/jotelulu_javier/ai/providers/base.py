"""Abstract base for AI provider implementations."""

from abc import ABC, abstractmethod
from typing import Any


class BaseProvider(ABC):
    @abstractmethod
    async def chat(self, messages: list[dict[str, str]], **_kwargs: Any) -> str:
        """Send a conversation and return the assistant reply text."""
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Short identifier, e.g. 'claude', 'openai', 'azure_openai'."""
        ...
