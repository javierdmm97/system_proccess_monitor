"""Build the configured AI provider from settings, or return None."""

import logging

from jotelulu_javier.ai.providers.base import BaseProvider
from jotelulu_javier.config import settings

logger = logging.getLogger(__name__)

_provider: BaseProvider | None = None
_initialized = False


def get_provider() -> BaseProvider | None:
    global _provider, _initialized
    if _initialized:
        return _provider
    _initialized = True

    name = (settings.ai_provider or "").lower().strip()
    try:
        if name == "claude":
            if not settings.anthropic_api_key:
                logger.warning("AI_PROVIDER=claude but ANTHROPIC_API_KEY is empty")
                return None
            from jotelulu_javier.ai.providers.claude import ClaudeProvider

            _provider = ClaudeProvider(api_key=settings.anthropic_api_key)
            logger.info("AI provider: Claude")

        elif name == "openai":
            if not settings.openai_api_key:
                logger.warning("AI_PROVIDER=openai but OPENAI_API_KEY is empty")
                return None
            from jotelulu_javier.ai.providers.openai_provider import OpenAIProvider

            _provider = OpenAIProvider(
                api_key=settings.openai_api_key,
                model=settings.openai_model,
            )
            logger.info("AI provider: OpenAI (%s)", settings.openai_model)

        elif name == "azure_openai":
            if not settings.azure_openai_api_key or not settings.azure_openai_endpoint:
                logger.warning(
                    "AI_PROVIDER=azure_openai but Azure credentials are incomplete"
                )
                return None
            from jotelulu_javier.ai.providers.azure_openai import AzureOpenAIProvider

            _provider = AzureOpenAIProvider(
                api_key=settings.azure_openai_api_key,
                endpoint=settings.azure_openai_endpoint,
                deployment=settings.azure_openai_deployment,
            )
            logger.info(
                "AI provider: Azure OpenAI (%s)", settings.azure_openai_deployment
            )

        elif name:
            logger.warning("Unknown AI_PROVIDER=%r, AI chat disabled", name)

    except Exception as exc:
        logger.warning("AI provider init failed: %s", exc)
        _provider = None

    return _provider


def reset_provider() -> None:
    """Force re-initialization (useful in tests)."""
    global _provider, _initialized
    _provider = None
    _initialized = False
