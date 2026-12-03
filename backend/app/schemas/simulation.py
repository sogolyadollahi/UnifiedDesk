from pydantic import BaseModel, Field, field_validator
from uuid import UUID


class SimulatedInboundMessageCreate(BaseModel):
    conversation_id: UUID
    content: str = Field(min_length=1, max_length=10_000)

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        content = value.strip()
        if not content:
            raise ValueError("Message content cannot be blank")
        return content
