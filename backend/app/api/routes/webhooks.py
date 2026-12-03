import hmac
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_db
from app.models.message import Message
from app.realtime.events import build_event
from app.realtime.manager import realtime_manager
from app.schemas.message import MessageRead
from app.services.telegram_service import receive_telegram_update
from app.services.automation_service import process_inbound_automations

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


async def publish_inbound_message(message: Message) -> None:
    response = MessageRead.model_validate(message)
    await realtime_manager.publish(
        build_event(
            "message.created",
            {
                "conversation_id": str(message.conversation_id),
                "message": response.model_dump(mode="json"),
            },
        )
    )
    await realtime_manager.publish(
        build_event(
            "conversation.updated",
            {"conversation_id": str(message.conversation_id)},
        )
    )


@router.post("/telegram")
async def telegram_webhook(
    update: dict[str, Any],
    db: AsyncSession = Depends(get_db),
    secret_token: str | None = Header(
        default=None, alias="X-Telegram-Bot-Api-Secret-Token"
    ),
) -> dict[str, bool]:
    configured_secret = settings.TELEGRAM_WEBHOOK_SECRET
    if not settings.TELEGRAM_BOT_TOKEN or not configured_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Telegram webhook is not configured",
        )
    if secret_token is None or not hmac.compare_digest(
        secret_token, configured_secret
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid Telegram webhook secret",
        )

    message = await receive_telegram_update(db, update)
    if message is not None:
        await process_inbound_automations(db, message)
        await publish_inbound_message(message)
    return {"ok": True}
