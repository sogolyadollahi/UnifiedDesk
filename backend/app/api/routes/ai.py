from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.base import AIProvider
from app.ai.factory import get_ai_provider
from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.realtime.events import build_event
from app.realtime.manager import realtime_manager
from app.schemas.ai import CopilotResponse
from app.services.ai_service import analyze_conversation

router = APIRouter(prefix="/ai", tags=["AI Copilot"])


@router.post(
    "/conversations/{conversation_id}/copilot",
    response_model=CopilotResponse,
)
async def post_copilot_analysis(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
    provider: AIProvider = Depends(get_ai_provider),
) -> CopilotResponse:
    result = await analyze_conversation(db, conversation_id, provider)
    await realtime_manager.publish(
        build_event(
            "conversation.updated",
            {
                "conversation_id": str(conversation_id),
                "intent": result.intent,
                "sentiment": result.sentiment,
            },
        )
    )
    return result
