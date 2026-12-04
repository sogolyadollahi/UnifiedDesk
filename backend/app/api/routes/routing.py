from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.conversation import Conversation
from app.models.user import User
from app.realtime.events import build_event
from app.realtime.manager import realtime_manager
from app.schemas.conversation import ConversationDetail
from app.schemas.routing import AutoAssignmentRequest, AutoAssignmentResponse
from app.services.conversation_service import get_conversation
from app.services.routing_service import (
    NoAvailableAgentError,
    auto_assign_conversation,
)

router = APIRouter(prefix="/routing", tags=["Routing"])


@router.post(
    "/conversations/{conversation_id}/assign",
    response_model=AutoAssignmentResponse,
)
async def route_conversation(
    conversation_id: UUID,
    payload: AutoAssignmentRequest,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> AutoAssignmentResponse:
    conversation = await get_conversation(db, conversation_id)
    try:
        updated = await auto_assign_conversation(
            db,
            conversation,
            strategy=payload.strategy,
            team_id=payload.team_id,
        )
    except NoAvailableAgentError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    await realtime_manager.publish(
        build_event(
            "conversation.assigned",
            {
                "conversation_id": str(updated.id),
                "assignee_id": str(updated.assignee_id),
                "team_id": str(updated.team_id),
                "strategy": payload.strategy.value,
            },
        )
    )
    await realtime_manager.publish(
        build_event(
            "conversation.updated",
            {"conversation_id": str(updated.id)},
        )
    )
    return AutoAssignmentResponse(
        conversation=ConversationDetail.model_validate(updated),
        strategy=payload.strategy,
        assigned_agent_id=updated.assignee_id,
    )
