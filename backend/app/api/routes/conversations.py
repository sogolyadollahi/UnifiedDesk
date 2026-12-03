from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.enums import ConversationStatus
from app.models.user import User
from app.realtime.events import build_event
from app.realtime.manager import realtime_manager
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
    return ConversationDetail.model_validate(conversation)


@router.patch("/{conversation_id}", response_model=ConversationDetail)
async def patch_conversation(
    conversation_id: UUID,
    changes: ConversationUpdate,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> ConversationDetail:
    conversation = await get_conversation(db, conversation_id)
    updated = await update_conversation(db, conversation, changes)
    response = ConversationDetail.model_validate(updated)
    await realtime_manager.publish(
        build_event(
            "conversation.updated",
            {
                "conversation_id": str(updated.id),
                "status": updated.status.value,
                "priority": updated.priority.value,
                "tags": updated.tags,
            },
        )
    )
    return response


@router.post("/{conversation_id}/assign", response_model=ConversationDetail)
async def post_assignment(
    conversation_id: UUID,
    assignment: ConversationAssignment,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> ConversationDetail:
    conversation = await get_conversation(db, conversation_id)
    updated = await assign_conversation(db, conversation, assignment)
    response = ConversationDetail.model_validate(updated)
    await realtime_manager.publish(
        build_event(
            "conversation.assigned",
            {
                "conversation_id": str(updated.id),
                "assignee_id": str(updated.assignee_id) if updated.assignee_id else None,
                "team_id": str(updated.team_id) if updated.team_id else None,
            },
        )
    )
    await realtime_manager.publish(
        build_event(
            "conversation.updated",
            {"conversation_id": str(updated.id)},
        )
    )
    return response
