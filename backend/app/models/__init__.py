"""SQLAlchemy model package.

Importing this module registers every model with Base.metadata for Alembic.
"""

from app.models.automation import AutomationLog, AutomationRule
from app.models.conversation import Conversation
from app.models.customer import Customer
from app.models.message import Message
from app.models.team import Team
from app.models.user import User

__all__ = [
    "AutomationLog",
    "AutomationRule",
    "Conversation",
    "Customer",
    "Message",
    "Team",
    "User",
]
