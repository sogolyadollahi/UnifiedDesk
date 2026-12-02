from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    users: Mapped[list[TeamMember]] = relationship(back_populates="team")
    conversations: Mapped[list[TeamConversation]] = relationship(
        back_populates="team"
    )


# These aliases keep relationship annotations readable without introducing
# runtime imports that would create circular dependencies.
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.conversation import Conversation as TeamConversation
    from app.models.user import User as TeamMember
