from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.enums import ConversationStatus
from app.models.user import User
from app.schemas.conversation import (
    ConversationAssignment,
    ConversationDetail,
    ConversationListResponse,
    ConversationSummary,
    ConversationUpdate,
)
from app.services.conversation_service import (
    assign_conversation,
    get_conversation,
    list_conversations,
    update_conversation,
)

router = APIRouter(prefix="/conversations")


@router.get("", response_model=ConversationListResponse)
async def read_conversations(
    conversation_status: ConversationStatus | None = Query(default=None, alias="status"),
    channel: str | None = Query(default=None, min_length=1, max_length=40),
    assignee_id: UUID | None = None,
    tag: str | None = Query(default=None, min_length=1, max_length=60),
    search: str | None = Query(default=None, min_length=1, max_length=160),
    cursor: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> ConversationListResponse:
    items, next_cursor = await list_conversations(
        db,
        limit=limit,
        cursor=cursor,
        conversation_status=conversation_status,
        channel=channel,
        assignee_id=assignee_id,
        tag=tag,
        search=search,
    )
    return ConversationListResponse(
        items=[ConversationSummary.model_validate(item) for item in items],
        next_cursor=next_cursor,
    )


@router.get("/{conversation_id}", response_model=ConversationDetail)
async def read_conversation(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> ConversationDetail:
    conversation = await get_conversation(db, conversation_id)
    return ConversationDetail(
        id=conversation.id,
        customer=conversation.customer,
        channel=conversation.channel,
        status=conversation.status,
        priority=conversation.priority,
        assignee=conversation.assignee,
        team=conversation.team,
        tags=conversation.tags,
        intent=conversation.intent,
        sentiment=conversation.sentiment,
        last_message_at=conversation.last_message_at,
        created_at=conversation.created_at,
        customer_id=conversation.customer_id,
        assignee_id=conversation.assignee_id,
        team_id=conversation.team_id,
        resolved_at=conversation.resolved_at,
        updated_at=conversation.updated_at,
    )


@router.patch("/{conversation_id}", response_model=ConversationDetail)
async def patch_conversation(
    conversation_id: UUID,
    changes: ConversationUpdate,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> ConversationDetail:
    conversation = await get_conversation(db, conversation_id)
    updated = await update_conversation(db, conversation, changes)
    return await read_conversation_from_model(updated)


@router.post("/{conversation_id}/assign", response_model=ConversationDetail)
async def post_assignment(
    conversation_id: UUID,
    assignment: ConversationAssignment,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> ConversationDetail:
    conversation = await get_conversation(db, conversation_id)
    updated = await assign_conversation(db, conversation, assignment)
    return await read_conversation_from_model(updated)


async def read_conversation_from_model(conversation) -> ConversationDetail:
    return ConversationDetail(
        id=conversation.id,
        customer=conversation.customer,
        channel=conversation.channel,
        status=conversation.status,
        priority=conversation.priority,
        assignee=conversation.assignee,
        team=conversation.team,
        tags=conversation.tags,
        intent=conversation.intent,
        sentiment=conversation.sentiment,
        last_message_at=conversation.last_message_at,
        created_at=conversation.created_at,
        customer_id=conversation.customer_id,
        assignee_id=conversation.assignee_id,
        team_id=conversation.team_id,
        resolved_at=conversation.resolved_at,
        updated_at=conversation.updated_at,
    )
