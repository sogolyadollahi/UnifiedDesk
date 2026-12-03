from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.automation import AutomationLog
from app.models.user import User
from app.schemas.automation import (
    AutomationDryRunRequest,
    AutomationDryRunResult,
    AutomationLogRead,
    AutomationRuleCreate,
    AutomationRuleRead,
    AutomationRuleUpdate,
)
from app.services.automation_service import (
    create_rule,
    delete_rule,
    dry_run_rule,
    get_rule,
    list_rules,
    update_rule,
)

router = APIRouter(prefix="/automations", tags=["Automations"])


@router.get("/rules", response_model=list[AutomationRuleRead])
async def read_rules(
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    return await list_rules(db)


@router.post(
    "/rules",
    response_model=AutomationRuleRead,
    status_code=status.HTTP_201_CREATED,
)
async def post_rule(
    payload: AutomationRuleCreate,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    return await create_rule(db, payload)


@router.get("/rules/{rule_id}", response_model=AutomationRuleRead)
async def read_rule(
    rule_id: UUID,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    return await get_rule(db, rule_id)


@router.patch("/rules/{rule_id}", response_model=AutomationRuleRead)
async def patch_rule(
    rule_id: UUID,
    payload: AutomationRuleUpdate,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    rule = await get_rule(db, rule_id)
    return await update_rule(db, rule, payload)


@router.delete("/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_rule(
    rule_id: UUID,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    rule = await get_rule(db, rule_id)
    await delete_rule(db, rule)


@router.get("/logs", response_model=list[AutomationLogRead])
async def read_logs(
    conversation_id: UUID | None = None,
    rule_id: UUID | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    statement = select(AutomationLog).order_by(AutomationLog.created_at.desc())
    if conversation_id is not None:
        statement = statement.where(AutomationLog.conversation_id == conversation_id)
    if rule_id is not None:
        statement = statement.where(AutomationLog.rule_id == rule_id)
    result = await db.execute(statement.limit(limit))
    return list(result.scalars().all())


@router.post(
    "/rules/{rule_id}/dry-run",
    response_model=AutomationDryRunResult,
)
async def post_dry_run(
    rule_id: UUID,
    payload: AutomationDryRunRequest,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    rule = await get_rule(db, rule_id)
    matched = dry_run_rule(
        rule,
        trigger=payload.trigger,
        content=payload.content,
        sentiment=payload.sentiment,
    )
    return AutomationDryRunResult(
        matched=matched,
        rule_id=rule.id,
        rule_name=rule.name,
        actions=rule.actions if matched else [],
    )
