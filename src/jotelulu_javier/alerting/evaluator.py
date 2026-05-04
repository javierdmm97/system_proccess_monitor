"""Evaluate alert rules against live snapshots and fire webhooks."""

import asyncio
import logging
import time
from typing import Any

from jotelulu_javier.alerting import repository as alert_repo
from jotelulu_javier.alerting.webhook import fire_webhook
from jotelulu_javier.db.connection import get_db

logger = logging.getLogger(__name__)

# In-memory: rule_id → unix timestamp of last fire (cooldown tracking)
_last_fired: dict[int, float] = {}

# Cached rules (refresh every 60 s to avoid hitting DB on every snapshot)
_cached_rules: list[dict[str, Any]] = []
_cache_ts: float = 0.0
_CACHE_TTL = 60.0

_OPERATORS = {
    "gt": lambda v, t: v > t,
    "gte": lambda v, t: v >= t,
    "lt": lambda v, t: v < t,
    "lte": lambda v, t: v <= t,
}


def _extract_metric(snapshot: dict[str, Any], metric: str) -> float | None:
    if metric == "ram_used_pct":
        total = snapshot.get("ram_total_bytes", 0)
        if total <= 0:
            return None
        return (snapshot.get("ram_used_bytes", 0) / total) * 100.0
    return snapshot.get(metric)


async def _get_rules() -> list[dict[str, Any]]:
    global _cached_rules, _cache_ts
    now = time.monotonic()
    if now - _cache_ts < _CACHE_TTL:
        return _cached_rules
    try:
        async with get_db() as db:
            _cached_rules = await alert_repo.get_enabled_rules(db)
        _cache_ts = now
    except Exception as exc:
        logger.debug("Rule cache refresh failed: %s", exc)
    return _cached_rules


async def evaluate_snapshot(snapshot: dict[str, Any]) -> None:
    rules = await _get_rules()
    if not rules:
        return

    now_ts = int(time.time())
    for rule in rules:
        rule_id = rule["id"]
        value = _extract_metric(snapshot, rule["metric"])
        if value is None:
            continue

        op_fn = _OPERATORS.get(rule["operator"], _OPERATORS["gt"])
        if not op_fn(value, rule["threshold"]):
            continue

        # Cooldown check
        last = _last_fired.get(rule_id, 0.0)
        if now_ts - last < rule["cooldown_s"]:
            continue

        _last_fired[rule_id] = now_ts
        message = (
            f"Alert '{rule['name']}': {rule['metric']} = {value:.2f} "
            f"({rule['operator']} {rule['threshold']})"
        )
        logger.warning(message)

        alert_data: dict[str, Any] = {
            "rule_id": rule_id,
            "ts": now_ts,
            "metric_value": value,
            "message": message,
        }

        async def _store_and_notify(r: dict[str, Any], a: dict[str, Any]) -> None:
            try:
                async with get_db() as db:
                    await alert_repo.insert_alert(db, a)
            except Exception as exc:
                logger.debug("Alert insert failed: %s", exc)
            webhook = r.get("webhook_url", "")
            if webhook:
                await fire_webhook(webhook, {**a, "rule_name": r["name"]})

        asyncio.create_task(_store_and_notify(rule, alert_data))


def invalidate_rule_cache() -> None:
    """Force rule reload on next evaluate call (call after rule changes)."""
    global _cache_ts
    _cache_ts = 0.0
