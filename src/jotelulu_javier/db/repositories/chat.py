"""DB operations for AI chat conversations and messages."""

import time
from typing import Any

import aiosqlite


async def create_conversation(
    db: aiosqlite.Connection, provider: str, title: str = "New Chat"
) -> int:
    cursor = await db.execute(
        "INSERT INTO chat_conversations (created_at, title, provider) VALUES (?, ?, ?)",
        (int(time.time()), title, provider),
    )
    await db.commit()
    return cursor.lastrowid  # type: ignore[return-value]


async def list_conversations(
    db: aiosqlite.Connection, limit: int = 50
) -> list[dict[str, Any]]:
    cursor = await db.execute(
        "SELECT c.id, c.created_at, c.title, c.provider, "
        "COUNT(m.id) AS message_count "
        "FROM chat_conversations c "
        "LEFT JOIN chat_messages m ON m.conversation_id = c.id "
        "GROUP BY c.id ORDER BY c.created_at DESC LIMIT ?",
        (limit,),
    )
    rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def get_conversation_messages(
    db: aiosqlite.Connection, conversation_id: int, limit: int = 100
) -> list[dict[str, Any]]:
    cursor = await db.execute(
        "SELECT id, conversation_id, ts, role, content "
        "FROM chat_messages WHERE conversation_id = ? "
        "ORDER BY ts ASC LIMIT ?",
        (conversation_id, limit),
    )
    rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def add_message(
    db: aiosqlite.Connection, conversation_id: int, role: str, content: str
) -> int:
    cursor = await db.execute(
        "INSERT INTO chat_messages (conversation_id, ts, role, content)"
        " VALUES (?, ?, ?, ?)",
        (conversation_id, int(time.time()), role, content),
    )
    await db.commit()
    return cursor.lastrowid  # type: ignore[return-value]


async def delete_conversation(db: aiosqlite.Connection, conversation_id: int) -> bool:
    cursor = await db.execute(
        "DELETE FROM chat_conversations WHERE id = ?", (conversation_id,)
    )
    await db.commit()
    return cursor.rowcount > 0


async def update_conversation_title(
    db: aiosqlite.Connection, conversation_id: int, title: str
) -> None:
    await db.execute(
        "UPDATE chat_conversations SET title = ? WHERE id = ?",
        (title, conversation_id),
    )
    await db.commit()
