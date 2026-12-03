from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import cast, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation
from app.models.customer import Customer
from app.models.enums import ConversationStatus, MessageDirection, MessageSenderType
from app.models.message import Message


def parse_telegram_message(update: dict[str, Any]) -> dict[str, str] | None:
    """Normalize a Telegram update into the channel-neutral fields we persist."""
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


async def receive_telegram_update(
    db: AsyncSession, update: dict[str, Any]
) -> Message | None:
    normalized = parse_telegram_message(update)
    if normalized is None:
        return None

    external_id = f"telegram:{normalized['chat_id']}:{normalized['message_id']}"
    existing = await db.scalar(
        select(Message).where(Message.external_message_id == external_id)
    )
    if existing is not None:
        return None

    identity = {"provider": "telegram", "chat_id": normalized["chat_id"]}
    customer = await db.scalar(
        select(Customer).where(
            cast(Customer.channel_identities, JSONB).contains([identity])
        )
    )
    if customer is None:
        customer = Customer(
            name=normalized["customer_name"],
            channel_identities=[identity],
            tags=[],
        )
        db.add(customer)
        await db.flush()
    elif not customer.name or customer.name == "Telegram customer":
        customer.name = normalized["customer_name"]

    conversation = await db.scalar(
        select(Conversation)
        .where(
            Conversation.customer_id == customer.id,
            Conversation.channel == "telegram",
            Conversation.status != ConversationStatus.RESOLVED,
        )
        .order_by(Conversation.last_message_at.desc().nullslast())
        .limit(1)
    )
    if conversation is None:
        conversation = Conversation(
            customer_id=customer.id,
            channel="telegram",
            status=ConversationStatus.OPEN,
            tags=[],
        )
        db.add(conversation)
        await db.flush()

    now = datetime.now(UTC)
    message = Message(
        conversation_id=conversation.id,
        direction=MessageDirection.INBOUND,
        sender_type=MessageSenderType.CUSTOMER,
        content=normalized["content"],
        content_type="text",
        ai_meta={"channel": "telegram", "username": normalized["username"]},
        external_message_id=external_id,
    )
    conversation.last_message_at = now
    db.add(message)
    await db.commit()
    await db.refresh(message)
    return message


async def get_telegram_chat_id(db: AsyncSession, conversation_id) -> str | None:
    conversation = await db.get(Conversation, conversation_id)
    if conversation is None or conversation.channel != "telegram":
        return None
    customer = await db.get(Customer, conversation.customer_id)
    if customer is None:
        return None
    for identity in customer.channel_identities:
        if identity.get("provider") == "telegram" and identity.get("chat_id"):
            return str(identity["chat_id"])
    return None
