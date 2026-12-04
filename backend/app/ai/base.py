from typing import Protocol

from app.schemas.ai import CopilotAnalysis


class AIProviderError(RuntimeError):
    """Raised when an AI provider cannot return a valid analysis."""


class AIProvider(Protocol):
    name: str

    async def analyze(self, messages: list[dict[str, str]]) -> CopilotAnalysis:
        """Analyze a chronological conversation transcript."""
