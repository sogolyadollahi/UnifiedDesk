from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import DateTime, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    # A customer may have identities on several channels; keep provider-specific
    # identifiers in JSON rather than coupling the core model to channel vendors.
    channel_identities: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, default=list
    )
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    conversations: Mapped[list[CustomerConversation]] = relationship(
        back_populates="customer", cascade="all, delete-orphan"
    )


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.conversation import Conversation as CustomerConversation
