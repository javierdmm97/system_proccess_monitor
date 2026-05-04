"""AI chat endpoints."""

from fastapi import APIRouter, HTTPException, Query

from jotelulu_javier.ai import chat_service
from jotelulu_javier.api.schemas_ai import (
    ChatMessageSchema,
    ChatRequest,
    ChatResponse,
    ChatStatusResponse,
    ConversationSchema,
)
from jotelulu_javier.config import settings
from jotelulu_javier.db.connection import get_db
from jotelulu_javier.db.repositories import chat as chat_repo

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.get("/status", response_model=ChatStatusResponse)
async def chat_status() -> ChatStatusResponse:
    return ChatStatusResponse(
        available=chat_service.is_ai_available(),
        provider=settings.ai_provider or "none",
        rag_enabled=settings.rag_enabled,
    )


@router.post("", response_model=ChatResponse)
async def send_message(body: ChatRequest) -> ChatResponse:
    result = await chat_service.chat(
        user_message=body.message,
        conversation_id=body.conversation_id,
    )
    return ChatResponse(**result)


@router.get("/conversations", response_model=list[ConversationSchema])
async def list_conversations(
    limit: int = Query(default=50, ge=1, le=200),
) -> list[ConversationSchema]:
    async with get_db() as db:
        rows = await chat_repo.list_conversations(db, limit=limit)
    return [ConversationSchema(**r) for r in rows]


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=list[ChatMessageSchema],
)
async def get_conversation_messages(conversation_id: int) -> list[ChatMessageSchema]:
    async with get_db() as db:
        rows = await chat_repo.get_conversation_messages(db, conversation_id)
    return [ChatMessageSchema(**r) for r in rows]


@router.delete("/conversations/{conversation_id}", status_code=204)
async def delete_conversation(conversation_id: int) -> None:
    async with get_db() as db:
        deleted = await chat_repo.delete_conversation(db, conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
