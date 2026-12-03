"""Rule management and deterministic automation execution."""
from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.channels.telegram import TelegramAdapter
from app.core.config import settings
from app.models.automation import AutomationLog, AutomationRule
from app.models.conversation import Conversation
from app.models.enums import (
    ConversationPriority,
    ConversationStatus,
    MessageDirection,
    MessageSenderType,
)
from app.models.message import Message
from app.models.team import Team
from app.schemas.automation import AutomationRuleCreate, AutomationRuleUpdate
from app.services.routing_service import (
    NoAvailableAgentError,
    RoutingStrategy,
    auto_assign_conversation,
)
from app.services.telegram_service import get_telegram_chat_id


async def list_rules(db: AsyncSession) -> list[AutomationRule]:
    result = await db.execute(
        select(AutomationRule).order_by(
            AutomationRule.execution_order, AutomationRule.created_at
        )
    )
    return list(result.scalars().all())


async def get_rule(db: AsyncSession, rule_id: UUID) -> AutomationRule:
    rule = await db.get(AutomationRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Automation rule not found")
    return rule


async def create_rule(
    db: AsyncSession, payload: AutomationRuleCreate
) -> AutomationRule:
    rule = AutomationRule(
        name=payload.name,
        enabled=payload.enabled,
        trigger=payload.trigger,
        conditions=payload.conditions,
        actions=[action.model_dump(exclude_none=True) for action in payload.actions],
        execution_order=payload.execution_order,
    )
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return rule


async def update_rule(
    db: AsyncSession, rule: AutomationRule, payload: AutomationRuleUpdate
) -> AutomationRule:
    values = payload.model_dump(exclude_unset=True)
    for key, value in values.items():
        if key == "actions" and value is not None:
            value = [item.model_dump(exclude_none=True) for item in payload.actions or []]
        setattr(rule, key, value)
    await db.commit()
    await db.refresh(rule)
    return rule


async def delete_rule(db: AsyncSession, rule: AutomationRule) -> None:
    await db.delete(rule)
    await db.commit()


def rule_matches(
    rule: AutomationRule,
    *,
    trigger: str,
    content: str,
    sentiment: float | None,
    is_first_message: bool = False,
) -> bool:
    if rule.trigger != trigger:
        return False
    conditions = rule.conditions or {}
    normalized = content.casefold()

    if trigger == "keyword_match":
        keywords = conditions.get("keywords", [])
        return bool(keywords) and any(
            str(keyword).casefold() in normalized for keyword in keywords
        )
    if trigger == "sentiment_negative":
        threshold = float(conditions.get("sentiment_below", -0.5))
        return sentiment is not None and sentiment < threshold
    if trigger == "message_received":
        if conditions.get("is_first_message") is True:
            return is_first_message
        return True
    if trigger == "agent_unavailable":
        return True
    return False


async def _send_auto_reply(
    db: AsyncSession, conversation: Conversation, content: str
) -> Message:
    external_id: str | None = None
    if conversation.channel == "telegram":
        if not settings.TELEGRAM_BOT_TOKEN:
            raise RuntimeError("Telegram integration is not configured")
        chat_id = await get_telegram_chat_id(db, conversation.id)
        if chat_id is None:
            raise RuntimeError("Telegram chat identity is missing")
        provider_id = await TelegramAdapter(settings.TELEGRAM_BOT_TOKEN).send_text(
            chat_id, content
        )
        external_id = f"telegram:{chat_id}:{provider_id}"

    message = Message(
        conversation_id=conversation.id,
        direction=MessageDirection.OUTBOUND,
        sender_type=MessageSenderType.BOT,
        content=content,
        content_type="text",
        ai_meta={"automation": True},
        external_message_id=external_id,
    )
    db.add(message)
    await db.flush()
    return message


async def _apply_action(
    db: AsyncSession,
    conversation: Conversation,
    action: dict[str, Any],
) -> dict[str, Any]:
    action_type = action.get("type")
    value = action.get("value")

    if action_type == "add_tag":
        tags = list(conversation.tags or [])
        if value not in tags:
            tags.append(value)
        conversation.tags = tags
        return {"type": action_type, "value": value}

    if action_type == "set_priority":
        conversation.priority = ConversationPriority(value)
        return {"type": action_type, "value": value}

    if action_type == "assign_to_team":
        team_id = UUID(str(value))
        team = await db.get(Team, team_id)
        if team is None:
            raise ValueError(f"Team '{team_id}' does not exist")
        conversation.team_id = team_id
        try:
            await auto_assign_conversation(
                db,
                conversation,
                strategy=RoutingStrategy.LEAST_LOADED,
                team_id=team_id,
                commit=False,
            )
        except NoAvailableAgentError:
            conversation.assignee_id = None
        return {"type": action_type, "team_id": str(team_id)}

    if action_type == "escalate_to_human":
        conversation.status = ConversationStatus.OPEN
        if conversation.priority in {
            ConversationPriority.LOW,
            ConversationPriority.NORMAL,
        }:
            conversation.priority = ConversationPriority.HIGH
        return {"type": action_type}

    if action_type == "send_auto_reply":
        if not isinstance(value, str) or not value.strip():
            raise ValueError("send_auto_reply requires non-empty text")
        message = await _send_auto_reply(db, conversation, value.strip())
        return {"type": action_type, "message_id": str(message.id)}

    raise ValueError(f"Unsupported automation action: {action_type}")


async def execute_automations(
    db: AsyncSession,
    conversation: Conversation,
    *,
    trigger: str,
    content: str,
    is_first_message: bool = False,
) -> list[dict[str, Any]]:
    """Evaluate enabled rules and persist an audit log for each matched rule."""
    rules_result = await db.execute(
        select(AutomationRule)
        .where(AutomationRule.enabled.is_(True), AutomationRule.trigger == trigger)
        .order_by(AutomationRule.execution_order, AutomationRule.created_at)
    )
    rules = list(rules_result.scalars().all())
    outcomes: list[dict[str, Any]] = []

    for rule in rules:
        if not rule_matches(
            rule,
            trigger=trigger,
            content=content,
            sentiment=conversation.sentiment,
            is_first_message=is_first_message,
        ):
            continue

        executed: list[dict[str, Any]] = []
        try:
            for action in rule.actions or []:
                executed.append(await _apply_action(db, conversation, action))
            await db.flush()
            db.add(
                AutomationLog(
                    rule_id=rule.id,
                    conversation_id=conversation.id,
                    succeeded=True,
                    details={"trigger": trigger, "actions_executed": executed},
                )
            )
            await db.commit()
            outcomes.append({"rule_id": str(rule.id), "succeeded": True})
        except Exception as exc:
            await db.rollback()
            # Reload state after rollback before recording the failed execution.
            conversation = await db.get(Conversation, conversation.id)
            db.add(
                AutomationLog(
                    rule_id=rule.id,
                    conversation_id=conversation.id,
                    succeeded=False,
                    details={"trigger": trigger, "actions_executed": executed},
                    error_message=str(exc)[:1000],
                )
            )
            await db.commit()
            outcomes.append(
                {"rule_id": str(rule.id), "succeeded": False, "error": str(exc)}
            )

    return outcomes


def dry_run_rule(
    rule: AutomationRule,
    *,
    trigger: str,
    content: str,
    sentiment: float | None,
    is_first_message: bool = False,
) -> bool:
    return rule_matches(
        rule,
        trigger=trigger,
        content=content,
        sentiment=sentiment,
        is_first_message=is_first_message,
    )


async def process_inbound_automations(
    db: AsyncSession, message: Message
) -> list[dict[str, Any]]:
    """Run all message-related triggers after an inbound message is persisted."""
    from sqlalchemy import func

    conversation = await db.get(Conversation, message.conversation_id)
    if conversation is None:
        return []
    message_count = await db.scalar(
        select(func.count(Message.id)).where(
            Message.conversation_id == message.conversation_id
        )
    )
    is_first_message = message_count == 1
    outcomes: list[dict[str, Any]] = []
    for trigger in ("message_received", "keyword_match", "sentiment_negative"):
        outcomes.extend(
            await execute_automations(
                db,
                conversation,
                trigger=trigger,
                content=message.content,
                is_first_message=is_first_message,
            )
        )
        conversation = await db.get(Conversation, message.conversation_id)
    return outcomes
