from typing import Any, Protocol


class ChannelAdapter(Protocol):
    def parse_inbound(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        """Normalize a provider payload into the internal message shape."""

    async def send_text(self, recipient_id: str, text: str) -> str:
        """Send a text message and return the provider's message identifier."""
