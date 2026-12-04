from sqlalchemy import ForeignKey, inspect
from sqlalchemy.orm import configure_mappers

from app.db.base import Base
from app.models import (
    AutomationLog,
    AutomationRule,
    Conversation,
    Customer,
    Message,
    Team,
    User,
)
from app.models.enums import (
    AgentStatus,
    ConversationPriority,
    ConversationStatus,
    MessageDirection,
    MessageSenderType,
    UserRole,
)


def test_all_initial_models_are_registered() -> None:
    configure_mappers()
    expected_tables = {
        "teams",
        "users",
        "customers",
        "conversations",
        "messages",
        "automation_rules",
        "automation_logs",
    }

    assert expected_tables.issubset(Base.metadata.tables.keys())


def test_model_classes_use_expected_tables() -> None:
    assert Team.__tablename__ == "teams"
    assert User.__tablename__ == "users"
    assert Customer.__tablename__ == "customers"
    assert Conversation.__tablename__ == "conversations"
    assert Message.__tablename__ == "messages"
    assert AutomationRule.__tablename__ == "automation_rules"
    assert AutomationLog.__tablename__ == "automation_logs"


def test_conversation_foreign_keys_are_defined() -> None:
    foreign_keys = {
        (column.name, next(iter(column.foreign_keys)).target_fullname)
        for column in Conversation.__table__.columns
        if column.foreign_keys
    }

    assert foreign_keys == {
        ("customer_id", "customers.id"),
        ("assignee_id", "users.id"),
        ("team_id", "teams.id"),
    }


def test_message_belongs_to_conversation() -> None:
    conversation_id = Message.__table__.c.conversation_id

    assert any(
        isinstance(constraint, ForeignKey)
        and constraint.target_fullname == "conversations.id"
        for constraint in conversation_id.foreign_keys
    )


def test_enum_values_match_api_contract() -> None:
    assert {item.value for item in UserRole} == {
        "admin",
        "supervisor",
        "agent",
    }
    assert {item.value for item in AgentStatus} == {
        "online",
        "away",
        "offline",
    }
    assert {item.value for item in ConversationStatus} == {
        "open",
        "pending",
        "resolved",
    }
    assert {item.value for item in ConversationPriority} == {
        "low",
        "normal",
        "high",
        "urgent",
    }
    assert {item.value for item in MessageDirection} == {"in", "out"}
    assert {item.value for item in MessageSenderType} == {
        "customer",
        "agent",
        "bot",
    }


def test_important_inbox_indexes_exist() -> None:
    conversation_indexes = {
        index.name for index in inspect(Conversation).local_table.indexes
    }
    message_indexes = {
        index.name for index in inspect(Message).local_table.indexes
    }

    assert "ix_conversations_status_last_message" in conversation_indexes
    assert "ix_messages_conversation_created" in message_indexes
