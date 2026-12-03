"""Development-only Telegram long-polling runner.

Run from the backend directory with: python -m scripts.telegram_poll
Delete any configured Telegram webhook before starting polling. The runner
forwards updates to the API's webhook endpoint so persistence and WebSocket
broadcasts happen in the API process.
"""

import asyncio
import logging

import httpx

from app.channels.telegram import TelegramAdapter, TelegramAPIError
from app.core.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("unifieddesk.telegram_poll")


async def main() -> None:
    if not settings.TELEGRAM_BOT_TOKEN:
        raise RuntimeError("Set TELEGRAM_BOT_TOKEN in the repository .env file")
    if not settings.TELEGRAM_WEBHOOK_SECRET:
        raise RuntimeError("Set TELEGRAM_WEBHOOK_SECRET in the repository .env file")

    adapter = TelegramAdapter(settings.TELEGRAM_BOT_TOKEN)
    api_base = "http://127.0.0.1:8000" + settings.API_PREFIX
    offset: int | None = None
    logger.info("Telegram polling started; waiting for customer messages")

    async with httpx.AsyncClient(timeout=15.0) as client:
        while True:
            try:
                updates = await adapter.get_updates(offset=offset, timeout=25)
                for update in updates:
                    update_id = update.get("update_id")
                    response = await client.post(
                        api_base + "/webhooks/telegram",
                        json=update,
                        headers={
                            "X-Telegram-Bot-Api-Secret-Token": settings.TELEGRAM_WEBHOOK_SECRET
                        },
                    )
                    response.raise_for_status()
                    if isinstance(update_id, int):
                        offset = update_id + 1
            except (TelegramAPIError, httpx.HTTPError):
                logger.exception("Telegram polling/forwarding failed; retrying shortly")
                await asyncio.sleep(3)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Telegram polling stopped")
