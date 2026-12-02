"""Seed a local UnifiedDesk database with repeatable demo data.

Run from the backend directory:
    python -m scripts.seed_demo

All records use deterministic UUIDs, so rerunning this script updates the same
demo records instead of creating duplicates. Demo credentials are local-only.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid5

from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import AsyncSessionLocal
from app.models import AutomationRule, Customer, Team, User
from app.models.automation import AutomationLog
from app.models.conversation import Conversation
from app.models.enums import (
    AgentStatus,
    ConversationPriority,
    ConversationStatus,
    MessageDirection,
    MessageSenderType,
    UserRole,
)
from app.models.message import Message

NAMESPACE = UUID("b1c9a6f0-3e6f-4f4a-9e2d-2f4e3f2a1c70")
DEMO_PASSWORD = "DemoPass123!"
PASSWORD_HASHER = PasswordHash.recommended()


def demo_id(key: str) -> UUID:
    """Return a stable UUID for a named demo record."""
    return uuid5(NAMESPACE, key)


async def seed_demo_data(session: AsyncSession) -> dict[str, int]:
    """Insert or refresh the deterministic demo dataset."""
    now = datetime.now(timezone.utc)

    team_specs = [
        ("support", "Customer Support", "Handles customer questions and issues."),
        ("sales", "Sales", "Handles product enquiries and new business."),
        ("success", "Customer Success", "Handles onboarding and account health."),
    ]
    teams: dict[str, Team] = {}
    for key, name, description in team_specs:
        team = await session.get(Team, demo_id(f"team:{key}"))
        if team is None:
            team = Team(id=demo_id(f"team:{key}"), name=name)
            session.add(team)
        team.name = name
        team.description = description
        teams[key] = team

    await session.flush()

    user_specs = [
        ("admin", "Alex Morgan", "admin@unifieddesk.demo", UserRole.ADMIN, AgentStatus.ONLINE, "support"),
        ("supervisor", "Sam Taylor", "supervisor@unifieddesk.demo", UserRole.SUPERVISOR, AgentStatus.ONLINE, "support"),
        ("agent1", "Jordan Lee", "jordan@unifieddesk.demo", UserRole.AGENT, AgentStatus.ONLINE, "support"),
        ("agent2", "Casey Rivera", "casey@unifieddesk.demo", UserRole.AGENT, AgentStatus.AWAY, "support"),
        ("agent3", "Morgan Chen", "morgan@unifieddesk.demo", UserRole.AGENT, AgentStatus.ONLINE, "sales"),
        ("agent4", "Riley Shah", "riley@unifieddesk.demo", UserRole.AGENT, AgentStatus.OFFLINE, "success"),
    ]
    users: dict[str, User] = {}
    for key, name, email, role, status, team_key in user_specs:
        user = await session.get(User, demo_id(f"user:{key}"))
        if user is None:
            user = User(
                id=demo_id(f"user:{key}"),
                email=email,
                password_hash=PASSWORD_HASHER.hash(DEMO_PASSWORD),
            )
            session.add(user)
        user.name = name
        user.email = email
        user.role = role
        user.status = status
        user.team_id = teams[team_key].id
        users[key] = user

    customer_specs = [
        ("customer1", "Olivia Bennett", [{"channel": "telegram", "external_id": "tg_10001"}], ["vip", "billing"], "Prefers concise updates."),
        ("customer2", "Noah Williams", [{"channel": "webchat", "external_id": "web_20001"}], ["new_customer"], "Recently created an account."),
        ("customer3", "Ava Martinez", [{"channel": "instagram", "external_id": "ig_30001"}], ["social"], None),
        ("customer4", "Liam Anderson", [{"channel": "whatsapp", "external_id": "wa_40001"}], ["order_issue"], "Order reference: UD-4821."),
        ("customer5", "Sophia Kim", [{"channel": "telegram", "external_id": "tg_10005"}], ["sales_lead"], None),
        ("customer6", "Ethan Patel", [{"channel": "webchat", "external_id": "web_20006"}], ["onboarding"], "Needs help with initial setup."),
    ]
    customers: dict[str, Customer] = {}
    for key, name, identities, tags, notes in customer_specs:
        customer = await session.get(Customer, demo_id(f"customer:{key}"))
        if customer is None:
            customer = Customer(id=demo_id(f"customer:{key}"))
            session.add(customer)
        customer.name = name
        customer.channel_identities = identities
        customer.tags = tags
        customer.notes = notes
        customers[key] = customer

    await session.flush()

    conversation_specs = [
        ("conv1", "customer1", "telegram", ConversationStatus.OPEN, ConversationPriority.URGENT, "agent1", "support", ["billing", "vip"], "refund", -0.75, 5),
        ("conv2", "customer2", "webchat", ConversationStatus.OPEN, ConversationPriority.NORMAL, "agent2", "support", ["setup"], "technical_support", 0.25, 2),
        ("conv3", "customer3", "instagram", ConversationStatus.PENDING, ConversationPriority.HIGH, "agent1", "support", ["social"], "complaint", -0.55, 18),
        ("conv4", "customer4", "whatsapp", ConversationStatus.OPEN, ConversationPriority.HIGH, "agent2", "support", ["order_issue"], "order_status", -0.2, 1),
        ("conv5", "customer5", "telegram", ConversationStatus.PENDING, ConversationPriority.NORMAL, "agent3", "sales", ["sales_lead"], "sales_inquiry", 0.65, 30),
        ("conv6", "customer6", "webchat", ConversationStatus.OPEN, ConversationPriority.LOW, "agent3", "sales", ["onboarding"], "onboarding", 0.7, 8),
        ("conv7", "customer1", "telegram", ConversationStatus.RESOLVED, ConversationPriority.NORMAL, "agent1", "support", ["billing"], "payment_question", 0.4, 48),
        ("conv8", "customer4", "whatsapp", ConversationStatus.RESOLVED, ConversationPriority.LOW, "agent2", "support", ["order_issue"], "order_status", 0.5, 72),
    ]
    conversations: dict[str, Conversation] = {}
    for key, customer_key, channel, status, priority, assignee_key, team_key, tags, intent, sentiment, hours_ago in conversation_specs:
        conversation = await session.get(Conversation, demo_id(f"conversation:{key}"))
        if conversation is None:
            conversation = Conversation(id=demo_id(f"conversation:{key}"))
            session.add(conversation)
        last_message_at = now - timedelta(hours=hours_ago)
        conversation.customer_id = customers[customer_key].id
        conversation.channel = channel
        conversation.status = status
        conversation.priority = priority
        conversation.assignee_id = users[assignee_key].id
        conversation.team_id = teams[team_key].id
        conversation.tags = tags
        conversation.intent = intent
        conversation.sentiment = sentiment
        conversation.last_message_at = last_message_at
        conversation.resolved_at = last_message_at if status == ConversationStatus.RESOLVED else None
        conversations[key] = conversation

    await session.flush()

    message_specs = [
        ("conv1", "customer", MessageDirection.INBOUND, MessageSenderType.CUSTOMER, "I was charged twice for my subscription. Can you check this?", 5, "msg1"),
        ("conv1", "agent", MessageDirection.OUTBOUND, MessageSenderType.AGENT, "I’m sorry about that. I’m checking the duplicate charge now.", 4, "msg2"),
        ("conv1", "customer", MessageDirection.INBOUND, MessageSenderType.CUSTOMER, "Thank you. I would appreciate a refund if it was duplicated.", 3, "msg3"),
        ("conv2", "customer", MessageDirection.INBOUND, MessageSenderType.CUSTOMER, "I cannot verify my email address.", 2, "msg4"),
        ("conv2", "agent", MessageDirection.OUTBOUND, MessageSenderType.AGENT, "Please check your spam folder and request a new verification link.", 1, "msg5"),
        ("conv3", "customer", MessageDirection.INBOUND, MessageSenderType.CUSTOMER, "I sent three messages yesterday and nobody replied.", 18, "msg6"),
        ("conv3", "agent", MessageDirection.OUTBOUND, MessageSenderType.AGENT, "You’re right to expect a faster response. I’m looking into this.", 17, "msg7"),
        ("conv4", "customer", MessageDirection.INBOUND, MessageSenderType.CUSTOMER, "My order UD-4821 has not moved for four days.", 1, "msg8"),
        ("conv5", "customer", MessageDirection.INBOUND, MessageSenderType.CUSTOMER, "Could you explain the team plan pricing for 15 users?", 30, "msg9"),
        ("conv5", "agent", MessageDirection.OUTBOUND, MessageSenderType.AGENT, "Certainly. I can outline the plan and available options.", 29, "msg10"),
        ("conv6", "customer", MessageDirection.INBOUND, MessageSenderType.CUSTOMER, "Where can I invite my colleagues to the workspace?", 8, "msg11"),
        ("conv6", "bot", MessageDirection.OUTBOUND, MessageSenderType.BOT, "You can invite teammates from Settings → Members.", 7, "msg12"),
        ("conv7", "customer", MessageDirection.INBOUND, MessageSenderType.CUSTOMER, "When will my invoice be available?", 48, "msg13"),
        ("conv7", "agent", MessageDirection.OUTBOUND, MessageSenderType.AGENT, "Your invoice is available in Billing → Invoices. I’ve also emailed a copy.", 47, "msg14"),
        ("conv8", "customer", MessageDirection.INBOUND, MessageSenderType.CUSTOMER, "Has my package been delivered?", 72, "msg15"),
        ("conv8", "agent", MessageDirection.OUTBOUND, MessageSenderType.AGENT, "Yes, the carrier confirmed delivery yesterday at 14:20.", 71, "msg16"),
    ]
    for conv_key, sender, direction, sender_type, content, hours_ago, message_key in message_specs:
        message = await session.get(Message, demo_id(f"message:{message_key}"))
        if message is None:
            message = Message(id=demo_id(f"message:{message_key}"))
            session.add(message)
        message.conversation_id = conversations[conv_key].id
        message.direction = direction
        message.sender_type = sender_type
        message.content = content
        message.content_type = "text"
        message.ai_meta = {}
        message.created_at = now - timedelta(hours=hours_ago)

    rule_specs = [
        ("rule_negative", "Escalate negative sentiment", "sentiment_negative", {"sentiment_below": -0.5}, [{"type": "set_priority", "value": "high"}, {"type": "escalate_to_human"}], 10),
        ("rule_refund", "Tag refund requests", "keyword_match", {"keywords": ["refund", "chargeback"]}, [{"type": "add_tag", "value": "refund_request"}], 20),
        ("rule_after_hours", "After-hours acknowledgement", "outside_business_hours", {}, [{"type": "send_auto_reply", "value": "Thanks for contacting us. Our team will reply during business hours."}], 30),
    ]
    for key, name, trigger, conditions, actions, order in rule_specs:
        rule = await session.get(AutomationRule, demo_id(f"automation:{key}"))
        if rule is None:
            rule = AutomationRule(id=demo_id(f"automation:{key}"))
            session.add(rule)
        rule.name = name
        rule.enabled = True
        rule.trigger = trigger
        rule.conditions = conditions
        rule.actions = actions
        rule.execution_order = order

    await session.commit()

    return {
        "teams": len(team_specs),
        "users": len(user_specs),
        "customers": len(customer_specs),
        "conversations": len(conversation_specs),
        "messages": len(message_specs),
        "automation_rules": len(rule_specs),
    }


async def main() -> None:
    async with AsyncSessionLocal() as session:
        counts = await seed_demo_data(session)

    print("UnifiedDesk demo data is ready.")
    for entity, count in counts.items():
        print(f"  {entity}: {count}")
    print("\nDemo login (all accounts use the same local-only password):")
    print("  admin@unifieddesk.demo")
    print("  supervisor@unifieddesk.demo")
    print("  jordan@unifieddesk.demo")
    print("  casey@unifieddesk.demo")
    print("  morgan@unifieddesk.demo")
    print("  riley@unifieddesk.demo")
    print(f"  Password: {DEMO_PASSWORD}")


if __name__ == "__main__":
    asyncio.run(main())
