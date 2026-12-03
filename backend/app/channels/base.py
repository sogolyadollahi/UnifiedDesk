from typing import Protocol


class TextChannelAdapter(Protocol):
    async def send_text(self, recipient_id: str, text: str) -> str:
        """Send a text message and return the provider's message identifier."""
