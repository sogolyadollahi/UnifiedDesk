from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.base import AIProvider, AIProviderError
from app.models.conversation import Conversation
from app.models.enums import MessageDirection, MessageSenderType
from app.models.message import Message
from app.schemas.ai import CopilotResponse
from app.services.automation_service import execute_automations


async def analyze_conversation(
    db: AsyncSession,
    conversation_id: UUID,
    provider: AIProvider,
) -> CopilotResponse:
    conversation = await db.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(100)
    )
    messages = list(reversed(result.scalars().all()))
    if not messages:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Add at least one message before running the AI copilot",
        )

    transcript = [
        {
            "role": "customer" if item.direction == MessageDirection.INBOUND else (
                "agent" if item.sender_type == MessageSenderType.AGENT else "assistant"
            ),
            "content": item.content,
        }
        for item in messages
    ]
    try:
        analysis = await provider.analyze(transcript)
    except AIProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    conversation.intent = analysis.intent
    conversation.sentiment = analysis.sentiment
    await db.commit()
    await db.refresh(conversation)

    automation_outcomes: list[dict] = []
    if analysis.sentiment < -0.25:
        latest_customer_message = next(
            (item["content"] for item in reversed(transcript) if item["role"] == "customer"),
            "",
        )
        automation_outcomes = await execute_automations(
            db,
            conversation,
            trigger="sentiment_negative",
            content=latest_customer_message,
        )
        await db.refresh(conversation)

    return CopilotResponse(
        conversation_id=conversation_id,
        provider=provider.name,
        automation_outcomes=automation_outcomes,
        **analysis.model_dump(),
    )
