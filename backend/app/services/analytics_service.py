from collections import Counter, defaultdict
from datetime import UTC, date, datetime, time, timedelta
from statistics import mean

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation
from app.models.enums import (
    ConversationStatus,
    MessageDirection,
    MessageSenderType,
)
from app.models.message import Message
from app.models.user import User
from app.schemas.analytics import (
    AgentWorkload,
    AnalyticsKpis,
    AnalyticsOverview,
    BreakdownMetric,
    DailyMetric,
)


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


async def get_analytics_overview(
    db: AsyncSession,
    period_days: int = 30,
    today: date | None = None,
) -> AnalyticsOverview:
    if period_days not in (7, 30, 90):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Period must be 7, 30, or 90 days",
        )

    end_date = today or datetime.now(UTC).date()
    start_date = end_date - timedelta(days=period_days - 1)
    start_at = datetime.combine(start_date, time.min, tzinfo=UTC)
    end_at = datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=UTC)

    conversation_result = await db.execute(
        select(Conversation).where(
            Conversation.created_at >= start_at,
            Conversation.created_at < end_at,
        )
    )
    conversations = list(conversation_result.scalars().all())
    conversation_ids = [item.id for item in conversations]

    if conversation_ids:
        message_result = await db.execute(
            select(Message)
            .where(Message.conversation_id.in_(conversation_ids))
            .order_by(Message.created_at.asc())
        )
        messages = list(message_result.scalars().all())
    else:
        messages = []

    user_result = await db.execute(select(User).order_by(User.name.asc()))
    users = list(user_result.scalars().all())

    by_conversation: dict[object, list[Message]] = defaultdict(list)
    for message in messages:
        by_conversation[message.conversation_id].append(message)

    first_response_minutes: list[float] = []
    resolution_hours: list[float] = []
    for conversation in conversations:
        thread = by_conversation.get(conversation.id, [])
        first_inbound = next(
            (
                _as_utc(message.created_at)
                for message in thread
                if message.direction == MessageDirection.INBOUND
            ),
            None,
        )
        if first_inbound:
            first_outbound = next(
                (
                    _as_utc(message.created_at)
                    for message in thread
                    if message.direction == MessageDirection.OUTBOUND
                    and message.sender_type == MessageSenderType.AGENT
                    and _as_utc(message.created_at) >= first_inbound
                ),
                None,
            )
            if first_outbound:
                first_response_minutes.append(
                    max(0.0, (first_outbound - first_inbound).total_seconds() / 60)
                )

        if conversation.status == ConversationStatus.RESOLVED and conversation.resolved_at:
            resolved_at = _as_utc(conversation.resolved_at)
            created_at = _as_utc(conversation.created_at)
            resolution_hours.append(
                max(0.0, (resolved_at - created_at).total_seconds() / 3600)
            )

    status_counts = Counter(item.status.value for item in conversations)
    channel_counts = Counter(item.channel for item in conversations)
    daily_conversations: Counter[str] = Counter()
    daily_resolved: Counter[str] = Counter()
    for conversation in conversations:
        created_day = _as_utc(conversation.created_at).date().isoformat()
        daily_conversations[created_day] += 1
        if conversation.status == ConversationStatus.RESOLVED and conversation.resolved_at:
            resolved_day = _as_utc(conversation.resolved_at).date().isoformat()
            if start_date <= date.fromisoformat(resolved_day) <= end_date:
                daily_resolved[resolved_day] += 1

    active_by_agent: Counter[object] = Counter()
    resolved_by_agent: Counter[object] = Counter()
    for conversation in conversations:
        if conversation.assignee_id is None:
            continue
        if conversation.status in (ConversationStatus.OPEN, ConversationStatus.PENDING):
            active_by_agent[conversation.assignee_id] += 1
        elif conversation.status == ConversationStatus.RESOLVED:
            resolved_by_agent[conversation.assignee_id] += 1

    agent_rows = [
        AgentWorkload(
            agent_id=user.id,
            name=user.name,
            active_conversations=active_by_agent[user.id],
            resolved_conversations=resolved_by_agent[user.id],
        )
        for user in users
        if active_by_agent[user.id] or resolved_by_agent[user.id]
    ]
    agent_rows.sort(
        key=lambda item: (
            item.active_conversations,
            item.resolved_conversations,
            item.name.casefold(),
        ),
        reverse=True,
    )

    return AnalyticsOverview(
        period_days=period_days,
        start_date=start_date,
        end_date=end_date,
        kpis=AnalyticsKpis(
            total_conversations=len(conversations),
            open_conversations=status_counts[ConversationStatus.OPEN.value],
            pending_conversations=status_counts[ConversationStatus.PENDING.value],
            resolved_conversations=status_counts[ConversationStatus.RESOLVED.value],
            avg_first_response_minutes=(
                round(mean(first_response_minutes), 1)
                if first_response_minutes
                else None
            ),
            avg_resolution_hours=(
                round(mean(resolution_hours), 1) if resolution_hours else None
            ),
            inbound_messages=sum(
                1 for message in messages
                if message.direction == MessageDirection.INBOUND
            ),
            outbound_messages=sum(
                1 for message in messages
                if message.direction == MessageDirection.OUTBOUND
            ),
        ),
        daily=[
            DailyMetric(
                date=date.fromisoformat((start_date + timedelta(days=offset)).isoformat()),
                conversations=daily_conversations[
                    (start_date + timedelta(days=offset)).isoformat()
                ],
                resolved=daily_resolved[
                    (start_date + timedelta(days=offset)).isoformat()
                ],
            )
            for offset in range(period_days)
        ],
        channels=[
            BreakdownMetric(label=label, count=count)
            for label, count in sorted(
                channel_counts.items(), key=lambda item: (-item[1], item[0])
            )
        ],
        statuses=[
            BreakdownMetric(label=label, count=status_counts[label])
            for label in ("open", "pending", "resolved")
        ],
        agents=agent_rows,
    )
