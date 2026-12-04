from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.models.user import User
from app.realtime.events import build_event
from app.realtime.manager import realtime_manager
from app.schemas.message import MessageRead
from app.schemas.simulation import SimulatedInboundMessageCreate
from app.services.simulation_service import receive_simulated_message
from app.services.automation_service import process_inbound_automations


router = APIRouter(prefix="/dev", tags=["Development tools"])


@router.post("/simulate-inbound", response_model=MessageRead, status_code=201)
async def simulate_inbound_message(
    payload: SimulatedInboundMessageCreate,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> MessageRead:
    if not (settings.DEBUG or settings.ENABLE_DEMO_TOOLS):
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Development tools are disabled",
        )

    message = await receive_simulated_message(
        db,
        payload.conversation_id,
        payload.content,
    )
    await process_inbound_automations(db, message)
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
