from fastapi import HTTPException, status

from app.ai.anthropic import AnthropicAIProvider
from app.ai.base import AIProvider
from app.ai.mock import MockAIProvider
from app.core.config import settings


def get_ai_provider() -> AIProvider:
    provider = settings.AI_PROVIDER.strip().lower()
    if provider == "mock":
        return MockAIProvider()
    if provider == "anthropic":
        if not settings.ANTHROPIC_API_KEY:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Anthropic is selected but ANTHROPIC_API_KEY is not configured",
            )
        return AnthropicAIProvider(
            api_key=settings.ANTHROPIC_API_KEY,
            model=settings.ANTHROPIC_MODEL,
        )
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=f"Unsupported AI_PROVIDER: {settings.AI_PROVIDER}",
    )
