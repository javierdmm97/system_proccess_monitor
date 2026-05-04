"""Alert rules and triggered alerts endpoints."""

from fastapi import APIRouter, HTTPException, Query

from jotelulu_javier.alerting import repository as alert_repo
from jotelulu_javier.alerting.evaluator import invalidate_rule_cache
from jotelulu_javier.api.schemas_ai import (
    AlertRuleCreate,
    AlertRuleSchema,
    AlertRuleUpdate,
    AlertSchema,
)
from jotelulu_javier.db.connection import get_db

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("/rules", response_model=list[AlertRuleSchema])
async def list_rules() -> list[AlertRuleSchema]:
    async with get_db() as db:
        rows = await alert_repo.list_rules(db)
    return [AlertRuleSchema(**{**r, "enabled": bool(r["enabled"])}) for r in rows]


@router.post("/rules", response_model=AlertRuleSchema, status_code=201)
async def create_rule(body: AlertRuleCreate) -> AlertRuleSchema:
    async with get_db() as db:
        rule_id = await alert_repo.insert_rule(db, body.model_dump())
        rules = await alert_repo.list_rules(db)
    created = next((r for r in rules if r["id"] == rule_id), None)
    if created is None:
        raise HTTPException(status_code=500, detail="Rule created but not found")
    invalidate_rule_cache()
    return AlertRuleSchema(**{**created, "enabled": bool(created["enabled"])})


@router.patch("/rules/{rule_id}", response_model=AlertRuleSchema)
async def update_rule(rule_id: int, body: AlertRuleUpdate) -> AlertRuleSchema:
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    async with get_db() as db:
        found = await alert_repo.update_rule(db, rule_id, updates)
        if not found:
            raise HTTPException(status_code=404, detail="Rule not found")
        rules = await alert_repo.list_rules(db)
    updated = next((r for r in rules if r["id"] == rule_id), None)
    if updated is None:
        raise HTTPException(status_code=404, detail="Rule not found after update")
    invalidate_rule_cache()
    return AlertRuleSchema(**{**updated, "enabled": bool(updated["enabled"])})


@router.delete("/rules/{rule_id}", status_code=204)
async def delete_rule(rule_id: int) -> None:
    async with get_db() as db:
        deleted = await alert_repo.delete_rule(db, rule_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Rule not found")
    invalidate_rule_cache()


@router.get("", response_model=list[AlertSchema])
async def list_alerts(
    limit: int = Query(default=100, ge=1, le=500),
    rule_id: int | None = Query(default=None),
) -> list[AlertSchema]:
    async with get_db() as db:
        rows = await alert_repo.list_alerts(db, limit=limit, rule_id=rule_id)
    return [AlertSchema(**{**r, "notified": bool(r["notified"])}) for r in rows]
