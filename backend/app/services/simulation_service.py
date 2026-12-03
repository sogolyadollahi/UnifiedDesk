from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation
from app.models.enums import ConversationStatus, MessageDirection, MessageSenderType
from app.models.message import Message


async def receive_simulated_message(
    db: AsyncSession,
    conversation_id: UUID,
    content: str,
) -> Message:
    conversation = await db.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    now = datetime.now(UTC)
    message = Message(
        conversation_id=conversation_id,
        direction=MessageDirection.INBOUND,
        sender_type=MessageSenderType.CUSTOMER,
        content=content,
        content_type="text",
        ai_meta={},
    )
    conversation.last_message_at = now
    if conversation.status == ConversationStatus.RESOLVED:
        conversation.status = ConversationStatus.OPEN
        conversation.resolved_at = None

    db.add(message)
    await db.commit()
    await db.refresh(message)
    return message
