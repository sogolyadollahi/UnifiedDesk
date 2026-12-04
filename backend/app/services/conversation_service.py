import base64
from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import selectinload
from sqlalchemy import cast
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation
from app.models.customer import Customer
from app.models.enums import ConversationStatus
from app.models.team import Team
from app.models.user import User
from app.schemas.conversation import ConversationAssignment, ConversationUpdate


def encode_cursor(activity_at: datetime, conversation_id: UUID) -> str:
    raw = f"{activity_at.isoformat()}|{conversation_id}"
    return base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")


def decode_cursor(cursor: str) -> tuple[datetime, UUID]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        raw = base64.urlsafe_b64decode(padded.encode()).decode()
        timestamp, conversation_id = raw.split("|", maxsplit=1)
        return datetime.fromisoformat(timestamp), UUID(conversation_id)
    except (ValueError, UnicodeDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid pagination cursor",
        ) from exc


async def list_conversations(
    db: AsyncSession,
    *,
    limit: int,
    cursor: str | None,
    conversation_status: ConversationStatus | None,
    channel: str | None,
    assignee_id: UUID | None,
    tag: str | None,
    search: str | None,
) -> tuple[list[Conversation], str | None]:
    activity_at = func.coalesce(
        Conversation.last_message_at, Conversation.created_at
    )
    statement = (
        select(Conversation)
        .options(
            selectinload(Conversation.customer),
            selectinload(Conversation.assignee),
            selectinload(Conversation.team),
        )
        .join(Customer, Conversation.customer_id == Customer.id)
    )

    if conversation_status is not None:
        statement = statement.where(Conversation.status == conversation_status)
    if channel:
        statement = statement.where(Conversation.channel == channel)
    if assignee_id:
        statement = statement.where(Conversation.assignee_id == assignee_id)
    if tag:
        statement = statement.where(cast(Conversation.tags, JSONB).contains([tag]))
    if search:
        statement = statement.where(Customer.name.ilike(f"%{search}%"))

    if cursor:
        cursor_at, cursor_id = decode_cursor(cursor)
        statement = statement.where(
            or_(
                activity_at < cursor_at,
                and_(activity_at == cursor_at, Conversation.id < cursor_id),
            )
        )

    statement = statement.order_by(activity_at.desc(), Conversation.id.desc())
    result = await db.execute(statement.limit(limit + 1))
    conversations = list(result.scalars().all())

    has_more = len(conversations) > limit
    page = conversations[:limit]
    next_cursor = None
    if has_more and page:
        last = page[-1]
        timestamp = last.last_message_at or last.created_at
        next_cursor = encode_cursor(timestamp, last.id)

    return page, next_cursor


async def get_conversation(
    db: AsyncSession, conversation_id: UUID
) -> Conversation:
    statement = (
        select(Conversation)
        .options(
            selectinload(Conversation.customer),
            selectinload(Conversation.assignee),
            selectinload(Conversation.team),
        )
        .where(Conversation.id == conversation_id)
    )
    result = await db.execute(statement)
    conversation = result.scalar_one_or_none()
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    return conversation


async def update_conversation(
    db: AsyncSession,
    conversation: Conversation,
    changes: ConversationUpdate,
) -> Conversation:
    values = changes.model_dump(exclude_unset=True)
    if "status" in values and values["status"] is not None:
        if values["status"] == ConversationStatus.RESOLVED:
            conversation.resolved_at = datetime.now(UTC)
        else:
            conversation.resolved_at = None
        conversation.status = values["status"]
    if "priority" in values and values["priority"] is not None:
        conversation.priority = values["priority"]
    if "tags" in values and values["tags"] is not None:
        conversation.tags = values["tags"]

    await db.commit()
    return await get_conversation(db, conversation.id)


async def assign_conversation(
    db: AsyncSession,
    conversation: Conversation,
    assignment: ConversationAssignment,
) -> Conversation:
    fields_set = assignment.model_fields_set
    selected_team_id = (
        assignment.team_id if "team_id" in fields_set else conversation.team_id
    )
    selected_assignee_id = (
        assignment.assignee_id
        if "assignee_id" in fields_set
        else conversation.assignee_id
    )

    if "team_id" in fields_set and assignment.team_id is not None:
        team = await db.get(Team, assignment.team_id)
        if team is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Team not found",
            )

    if selected_assignee_id is not None and (
        "assignee_id" in fields_set or "team_id" in fields_set
    ):
        agent = await db.get(User, selected_assignee_id)
        if agent is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assignee not found",
            )
        if selected_team_id is not None and agent.team_id != selected_team_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Assignee does not belong to the selected team",
            )

    if "team_id" in fields_set:
        conversation.team_id = assignment.team_id
    if "assignee_id" in fields_set:
        conversation.assignee_id = selected_assignee_id

    await db.commit()
    return await get_conversation(db, conversation.id)
