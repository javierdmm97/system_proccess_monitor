"""RAG vector store: Chroma when available, keyword fallback otherwise."""

import logging
from typing import Any

logger = logging.getLogger(__name__)

try:
    import chromadb
    from chromadb.config import Settings as ChromaSettings

    _CHROMA_AVAILABLE = True
except Exception:
    _CHROMA_AVAILABLE = False

# Module-level in-memory fallback docs (populated by seeder)
_fallback_docs: list[dict[str, str]] = []
_chroma_collection: Any = None


def is_chroma_available() -> bool:
    return _CHROMA_AVAILABLE


def init_chroma(persist_path: str) -> Any | None:
    global _chroma_collection
    if not _CHROMA_AVAILABLE:
        return None
    try:
        client = chromadb.PersistentClient(
            path=persist_path,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        _chroma_collection = client.get_or_create_collection(
            "spm_kb",
            metadata={"hnsw:space": "cosine"},
        )
        logger.info("Chroma collection ready (path=%s)", persist_path)
        return _chroma_collection
    except Exception as exc:
        logger.warning("Chroma init failed, using keyword fallback: %s", exc)
        return None


def seed_chroma(collection: Any, docs: list[dict[str, str]]) -> None:
    if collection is None:
        return
    existing = collection.count()
    if existing >= len(docs):
        return
    try:
        collection.upsert(
            ids=[d["id"] for d in docs],
            documents=[d["content"] for d in docs],
            metadatas=[{"title": d["title"]} for d in docs],
        )
        logger.info("Seeded %d KB articles into Chroma", len(docs))
    except Exception as exc:
        logger.warning("Chroma seed failed: %s", exc)


def seed_fallback(docs: list[dict[str, str]]) -> None:
    global _fallback_docs
    _fallback_docs = list(docs)
    logger.info("Keyword fallback KB loaded with %d articles", len(docs))


def _keyword_score(query: str, text: str) -> float:
    query_words = set(query.lower().split())
    text_words = set(text.lower().split())
    if not query_words:
        return 0.0
    return len(query_words & text_words) / len(query_words)


def query(text: str, n_results: int = 3) -> list[dict[str, str]]:
    """Return top-N relevant KB snippets for the given query text."""
    if _chroma_collection is not None:
        try:
            result = _chroma_collection.query(
                query_texts=[text],
                n_results=min(n_results, _chroma_collection.count() or 1),
                include=["documents", "metadatas"],
            )
            docs = result.get("documents", [[]])[0]
            metas = result.get("metadatas", [[]])[0]
            return [
                {"title": m.get("title", ""), "content": d} for m, d in zip(metas, docs)
            ]
        except Exception as exc:
            logger.debug("Chroma query failed, falling back: %s", exc)

    # Keyword fallback
    scored = [
        (_keyword_score(text, f"{d['title']} {d['content']}"), d)
        for d in _fallback_docs
    ]
    scored.sort(key=lambda x: -x[0])
    return [d for _, d in scored[:n_results] if _ > 0]
