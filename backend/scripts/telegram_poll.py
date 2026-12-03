"""Development-only Telegram long-polling runner.

Run from the backend directory with: python -m scripts.telegram_poll
Delete any configured Telegram webhook before starting polling.
"""

import asyncio
import logging

from app.channels.telegram import TelegramAdapter, TelegramAPIError
from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.models.message import Message
from app.realtime.events import build_event
from app.realtime.manager import realtime_manager
from app.schemas.message import MessageRead
from app.services.telegram_service import receive_telegram_update

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("unifieddesk.telegram_poll")


async def publish_message(message: Message) -> None:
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


async def main() -> None:
    if not settings.TELEGRAM_BOT_TOKEN:
        raise RuntimeError("Set TELEGRAM_BOT_TOKEN in the repository .env file")

    adapter = TelegramAdapter(settings.TELEGRAM_BOT_TOKEN)
    offset: int | None = None
    logger.info("Telegram polling started; waiting for customer messages")

    while True:
        try:
            updates = await adapter.get_updates(offset=offset, timeout=25)
            for update in updates:
                update_id = update.get("update_id")
                if isinstance(update_id, int):
                    offset = update_id + 1
                async with AsyncSessionLocal() as db:
                    message = await receive_telegram_update(db, update)
                if message is not None:
                    await publish_message(message)
        except TelegramAPIError:
            logger.exception("Telegram polling request failed; retrying shortly")
            await asyncio.sleep(3)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Telegram polling stopped")
