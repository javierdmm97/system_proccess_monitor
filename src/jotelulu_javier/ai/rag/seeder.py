"""Initialise the RAG knowledge base on startup."""

import logging

from jotelulu_javier.config import settings
from jotelulu_javier.ai.rag.seed_data import KB_ARTICLES
from jotelulu_javier.ai.rag import vector_store

logger = logging.getLogger(__name__)


def init_rag() -> None:
    """Called once at startup. Seeds both Chroma (if available) and keyword fallback."""
    vector_store.seed_fallback(KB_ARTICLES)

    if not settings.rag_enabled:
        logger.info("RAG disabled (RAG_ENABLED=false); using keyword fallback only")
        return

    collection = vector_store.init_chroma(settings.rag_chroma_path)
    if collection is not None:
        vector_store.seed_chroma(collection, KB_ARTICLES)
