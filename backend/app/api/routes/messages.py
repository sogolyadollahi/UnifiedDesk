from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.message import MessageCreate, MessageListResponse, MessageRead
from app.services.message_service import create_agent_message, list_messages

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
    status_code=201,
)
async def post_message(
    conversation_id: UUID,
    message_data: MessageCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MessageRead:
    message = await create_agent_message(
        db,
        conversation_id,
        current_user,
        message_data,
    )
    return MessageRead.model_validate(message)
