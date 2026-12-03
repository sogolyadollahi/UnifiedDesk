from __future__ import annotations

from typing import Any

import httpx


class TelegramAPIError(RuntimeError):
    """Raised when Telegram rejects an API request or cannot be reached."""


def parse_telegram_message(update: dict[str, Any]) -> dict[str, str] | None:
    """Convert a Telegram message update into channel-neutral fields."""
    message = update.get("message")
    if not isinstance(message, dict):
        return None

    chat = message.get("chat")
    sender = message.get("from") or {}
    if not isinstance(chat, dict) or chat.get("id") is None:
        return None

    content = message.get("text") or message.get("caption")
    if not isinstance(content, str) or not content.strip():
        return None

    first_name = sender.get("first_name", "") if isinstance(sender, dict) else ""
    last_name = sender.get("last_name", "") if isinstance(sender, dict) else ""
    username = sender.get("username", "") if isinstance(sender, dict) else ""
    display_name = " ".join(part for part in (first_name, last_name) if part).strip()
    if not display_name and username:
        display_name = f"@{username}"

    message_id = message.get("message_id")
    if message_id is None:
        return None

    return {
        "chat_id": str(chat["id"]),
        "message_id": str(message_id),
        "content": content.strip(),
        "customer_name": display_name or "Telegram customer",
        "username": str(username),
    }


class TelegramAdapter:
    """Small async adapter around the official Telegram Bot HTTP API."""

    API_BASE = "https://api.telegram.org"

    def __init__(self, bot_token: str) -> None:
        if not bot_token.strip():
            raise ValueError("Telegram bot token is required")
        self._bot_token = bot_token

    @property
    def _base_url(self) -> str:
        return f"{self.API_BASE}/bot{self._bot_token}"

    async def _request(
        self,
        method: str,
        *,
        payload: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float = 20.0,
    ) -> Any:
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{self._base_url}/{method}", json=payload, params=params
                )
                response.raise_for_status()
                body = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise TelegramAPIError("Telegram API request failed") from exc

        if not isinstance(body, dict) or body.get("ok") is not True:
            description = body.get("description", "Unknown Telegram API error") if isinstance(body, dict) else "Invalid Telegram API response"
            raise TelegramAPIError(str(description))
        return body.get("result")

    def parse_inbound(self, update: dict[str, Any]) -> dict[str, str] | None:
        return parse_telegram_message(update)

    async def send_text(self, recipient_id: str, text: str) -> str:
        result = await self._request(
            "sendMessage",
            payload={"chat_id": recipient_id, "text": text},
        )
        message_id = result.get("message_id") if isinstance(result, dict) else None
        if message_id is None:
            raise TelegramAPIError("Telegram response did not include a message ID")
        return str(message_id)

    async def get_updates(
        self, *, offset: int | None = None, timeout: int = 25
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"timeout": timeout, "allowed_updates": '["message"]'}
        if offset is not None:
            params["offset"] = offset
        result = await self._request(
            "getUpdates", params=params, timeout=float(timeout + 10)
        )
        if isinstance(result, list):
            return [item for item in result if isinstance(item, dict)]
        return []
