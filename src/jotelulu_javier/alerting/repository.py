"""DB operations for alert rules and triggered alerts."""

import time
from typing import Any

import aiosqlite


async def list_rules(db: aiosqlite.Connection) -> list[dict[str, Any]]:
    cursor = await db.execute(
        "SELECT id, name, metric, threshold, operator, webhook_url,"
        " cooldown_s, enabled FROM alert_rules ORDER BY id"
    )
    rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def get_enabled_rules(db: aiosqlite.Connection) -> list[dict[str, Any]]:
    cursor = await db.execute(
        "SELECT id, name, metric, threshold, operator, webhook_url, cooldown_s "
        "FROM alert_rules WHERE enabled = 1"
    )
    rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def insert_rule(db: aiosqlite.Connection, rule: dict[str, Any]) -> int:
    cursor = await db.execute(
        "INSERT INTO alert_rules"
        " (name, metric, threshold, operator, webhook_url, cooldown_s, enabled)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            rule["name"],
            rule["metric"],
            rule["threshold"],
            rule.get("operator", "gt"),
            rule.get("webhook_url", ""),
            rule.get("cooldown_s", 300),
            1 if rule.get("enabled", True) else 0,
        ),
    )
    await db.commit()
    return cursor.lastrowid  # type: ignore[return-value]


async def update_rule(
    db: aiosqlite.Connection, rule_id: int, updates: dict[str, Any]
) -> bool:
    allowed = {
        "name",
        "metric",
        "threshold",
        "operator",
        "webhook_url",
        "cooldown_s",
        "enabled",
    }
    fields = {k: v for k, v in updates.items() if k in allowed and v is not None}
    if not fields:
        return False
    # coerce bool enabled → int
    if "enabled" in fields:
        fields["enabled"] = 1 if fields["enabled"] else 0
    set_clause = ", ".join(f"{k} = ?" for k in fields)
    cursor = await db.execute(
        f"UPDATE alert_rules SET {set_clause} WHERE id = ?",
        (*fields.values(), rule_id),
    )
    await db.commit()
    return cursor.rowcount > 0


async def delete_rule(db: aiosqlite.Connection, rule_id: int) -> bool:
    cursor = await db.execute("DELETE FROM alert_rules WHERE id = ?", (rule_id,))
    await db.commit()
    return cursor.rowcount > 0


async def insert_alert(db: aiosqlite.Connection, alert: dict[str, Any]) -> int:
    cursor = await db.execute(
        "INSERT INTO alerts (rule_id, ts, metric_value, message, notified)"
        " VALUES (?, ?, ?, ?, ?)",
        (
            alert["rule_id"],
            alert.get("ts", int(time.time())),
            alert["metric_value"],
            alert.get("message", ""),
            0,
        ),
    )
    await db.commit()
    return cursor.lastrowid  # type: ignore[return-value]


async def list_alerts(
    db: aiosqlite.Connection, limit: int = 100, rule_id: int | None = None
) -> list[dict[str, Any]]:
    if rule_id is not None:
        cursor = await db.execute(
            "SELECT a.id, a.rule_id, a.ts, a.metric_value, a.message,"
            " a.notified, r.name"
            " FROM alerts a JOIN alert_rules r ON r.id = a.rule_id"
            " WHERE a.rule_id = ? ORDER BY a.ts DESC LIMIT ?",
            (rule_id, limit),
        )
    else:
        cursor = await db.execute(
            "SELECT a.id, a.rule_id, a.ts, a.metric_value, a.message,"
            " a.notified, r.name"
            " FROM alerts a JOIN alert_rules r ON r.id = a.rule_id"
            " ORDER BY a.ts DESC LIMIT ?",
            (limit,),
        )
    rows = await cursor.fetchall()
    return [dict(r) for r in rows]
