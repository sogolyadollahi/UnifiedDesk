from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.channels.telegram import TelegramAPIError, TelegramAdapter
from app.core.config import settings
from app.db.session import get_db
from app.models.conversation import Conversation
from app.models.user import User
from app.realtime.events import build_event
from app.realtime.manager import realtime_manager
from app.schemas.message import MessageCreate, MessageListResponse, MessageRead
from app.services.message_service import create_agent_message, list_messages
from app.services.telegram_service import get_telegram_chat_id

router = APIRouter(prefix="/conversations")


@router.get("/{conversation_id}/messages", response_model=MessageListResponse)
async def read_messages(
    conversation_id: UUID,
    cursor: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> MessageListResponse:
    items, next_cursor = await list_messages(
        db,
        conversation_id,
        limit=limit,
        cursor=cursor,
    )
    return MessageListResponse(
        items=[MessageRead.model_validate(item) for item in items],
        next_cursor=next_cursor,
    )


@router.post(
    "/{conversation_id}/messages",
    response_model=MessageRead,
    status_code=status.HTTP_201_CREATED,
)
async def post_message(
    conversation_id: UUID,
    message_data: MessageCreate,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> MessageRead:
    external_message_id: str | None = None
    conversation = await db.get(Conversation, conversation_id)

    if conversation is not None and conversation.channel == "telegram":
        if not settings.TELEGRAM_BOT_TOKEN:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Telegram integration is not configured",
            )
        chat_id = await get_telegram_chat_id(db, conversation_id)
        if chat_id is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Telegram chat identity is missing for this customer",
            )
        try:
            provider_message_id = await TelegramAdapter(
                settings.TELEGRAM_BOT_TOKEN
            ).send_text(chat_id, message_data.content)
        except TelegramAPIError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Telegram could not deliver the message",
            ) from exc
        external_message_id = f"telegram:{chat_id}:{provider_message_id}"

    message = await create_agent_message(
        db,
        conversation_id,
        message_data,
        external_message_id=external_message_id,
    )
    message_response = MessageRead.model_validate(message)
    await realtime_manager.publish(
        build_event(
            "message.created",
            {
                "conversation_id": str(message.conversation_id),
                "message": message_response.model_dump(mode="json"),
            },
        )
    )
    await realtime_manager.publish(
        build_event(
            "conversation.updated",
            {"conversation_id": str(message.conversation_id)},
        )
    )
    return message_response
