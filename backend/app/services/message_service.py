import base64
from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation
from app.models.enums import MessageDirection, MessageSenderType
from app.models.message import Message
from app.schemas.message import MessageCreate


def encode_message_cursor(created_at: datetime, message_id: UUID) -> str:
    raw = f"{created_at.isoformat()}|{message_id}"
    return base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")


def decode_message_cursor(cursor: str) -> tuple[datetime, UUID]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        raw = base64.urlsafe_b64decode(padded.encode()).decode()
        timestamp, message_id = raw.split("|", maxsplit=1)
        return datetime.fromisoformat(timestamp), UUID(message_id)
    except (ValueError, UnicodeDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid message pagination cursor",
        ) from exc


async def list_messages(
    db: AsyncSession,
    conversation_id: UUID,
    *,
    limit: int,
    cursor: str | None,
) -> tuple[list[Message], str | None]:
    conversation = await db.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    statement = select(Message).where(Message.conversation_id == conversation_id)
    if cursor:
        cursor_at, cursor_id = decode_message_cursor(cursor)
        statement = statement.where(
            or_(
                Message.created_at < cursor_at,
                and_(
                    Message.created_at == cursor_at,
                    Message.id < cursor_id,
                ),
            )
        )

    result = await db.execute(
        statement.order_by(Message.created_at.desc(), Message.id.desc()).limit(
            limit + 1
        )
    )
    descending_messages = list(result.scalars().all())
    has_more = len(descending_messages) > limit
    page = descending_messages[:limit]

    next_cursor = None
    if has_more and page:
        oldest_message = page[-1]
        next_cursor = encode_message_cursor(
            oldest_message.created_at, oldest_message.id
        )

    return list(reversed(page)), next_cursor


async def create_agent_message(
    db: AsyncSession,
    conversation_id: UUID,
    message_data: MessageCreate,
    *,
    external_message_id: str | None = None,
) -> Message:
    conversation = await db.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    message = Message(
        conversation_id=conversation_id,
        direction=MessageDirection.OUTBOUND,
        sender_type=MessageSenderType.AGENT,
        content=message_data.content,
        content_type=message_data.content_type,
        ai_meta={},
        external_message_id=external_message_id,
    )
    conversation.last_message_at = datetime.now(UTC)
    db.add(message)
    await db.commit()
    await db.refresh(message)
    return message
