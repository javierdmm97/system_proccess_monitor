"""Orchestrate a single chat turn: RAG → prompt → provider → DB."""

import logging
from typing import Any

from jotelulu_javier.ai import prompt_builder
from jotelulu_javier.ai.providers.factory import get_provider
from jotelulu_javier.ai.rag import vector_store
from jotelulu_javier.config import settings
from jotelulu_javier.db.connection import get_db
from jotelulu_javier.db.repositories import chat as chat_repo
from jotelulu_javier.db.repositories.snapshots import query_latest_snapshot

logger = logging.getLogger(__name__)


def is_ai_available() -> bool:
    return get_provider() is not None


async def _get_latest_snapshot() -> dict[str, Any] | None:
    try:
        async with get_db() as db:
            return await query_latest_snapshot(db)
    except Exception:
        return None


async def chat(
    user_message: str,
    conversation_id: int | None = None,
) -> dict[str, Any]:
    provider = get_provider()
    if provider is None:
        return {
            "conversation_id": None,
            "message_id": None,
            "content": (
                "AI chat is not configured. Set AI_PROVIDER and the corresponding "
                "API key in your .env file to enable this feature."
            ),
            "provider": "none",
            "rag_sources": [],
        }

    async with get_db() as db:
        # Create or reuse conversation
        if conversation_id is None:
            title = user_message[:60] + ("…" if len(user_message) > 60 else "")
            conversation_id = await chat_repo.create_conversation(
                db, provider.name, title
            )
        else:
            # Verify it exists
            msgs = await chat_repo.get_conversation_messages(
                db, conversation_id, limit=1
            )
            if not msgs:
                conversation_id = await chat_repo.create_conversation(db, provider.name)

        # Load history (last N turns)
        raw_history = await chat_repo.get_conversation_messages(
            db, conversation_id, limit=settings.chat_max_history
        )
        history = [{"role": m["role"], "content": m["content"]} for m in raw_history]

    # Gather context
    snapshot = await _get_latest_snapshot()
    rag_results = (
        vector_store.query(user_message, n_results=3) if settings.rag_enabled else []
    )

    # Optionally get current causes from analyzer
    causes: list[dict[str, Any]] = []
    if snapshot:
        try:
            from jotelulu_javier.core.analyzer import detect_top_causes

            causes = [
                c.__dict__ if hasattr(c, "__dict__") else dict(c)
                for c in detect_top_causes([snapshot])
            ]
        except Exception:
            pass

    messages = prompt_builder.build_messages(
        user_message=user_message,
        history=history,
        snapshot=snapshot,
        causes=causes,
        rag_results=rag_results,
    )

    try:
        reply = await provider.chat(messages)
    except Exception as exc:
        logger.error("AI provider error: %s", exc)
        reply = f"The AI provider returned an error: {exc}"

    async with get_db() as db:
        await chat_repo.add_message(db, conversation_id, "user", user_message)
        message_id = await chat_repo.add_message(
            db, conversation_id, "assistant", reply
        )

    return {
        "conversation_id": conversation_id,
        "message_id": message_id,
        "content": reply,
        "provider": provider.name,
        "rag_sources": [r.get("title", "") for r in rag_results],
    }
