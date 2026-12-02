"""Repeatable local demo seeder. Run from backend: python -m app.db.seed."""

import asyncio
import os
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid5

from pwdlib import PasswordHash

from app.db.session import AsyncSessionLocal, engine
from app.models import AutomationLog, AutomationRule, Conversation, Customer, Message, Team, User
from app.models.enums import AgentStatus, ConversationPriority, ConversationStatus, MessageDirection, MessageSenderType, UserRole

_NAMESPACE = UUID("a11ce000-0000-4000-8000-000000000001")
_DEMO_PASSWORD = os.getenv("UNIFIEDDESK_DEMO_PASSWORD", "ChangeMe123!")


def _id(key: str) -> UUID:
    # Stable primary keys make merge() an upsert on repeated runs.
    return uuid5(_NAMESPACE, key)


def build_demo_records(password_hash: str, now: datetime | None = None) -> dict[str, list[object]]:
    """Build a coherent dataset without database I/O."""
    now = now or datetime.now(UTC)
    tids = {key: _id(f"team-{key}") for key in ("support", "sales", "retention")}
    uids = {key: _id(f"user-{key}") for key in ("admin", "supervisor", "sara", "michael", "leyla")}
    cids = [_id(f"customer-{i}") for i in range(1, 7)]

    teams = [
        Team(id=tids["support"], name="Customer Support", description="General inquiries and technical support."),
        Team(id=tids["sales"], name="Sales", description="Product questions and new business inquiries."),
        Team(id=tids["retention"], name="Retention", description="Complaints and customer retention."),
    ]
    users = [
        User(id=uids["admin"], name="Alex Morgan", email="admin@unifieddesk.demo", password_hash=password_hash, role=UserRole.ADMIN, status=AgentStatus.ONLINE),
        User(id=uids["supervisor"], name="Jordan Lee", email="supervisor@unifieddesk.demo", password_hash=password_hash, role=UserRole.SUPERVISOR, status=AgentStatus.ONLINE, team_id=tids["support"]),
        User(id=uids["sara"], name="Sara Chen", email="sara@unifieddesk.demo", password_hash=password_hash, role=UserRole.AGENT, status=AgentStatus.ONLINE, team_id=tids["support"]),
        User(id=uids["michael"], name="Michael Reed", email="michael@unifieddesk.demo", password_hash=password_hash, role=UserRole.AGENT, status=AgentStatus.AWAY, team_id=tids["sales"]),
        User(id=uids["leyla"], name="Leyla Demir", email="leyla@unifieddesk.demo", password_hash=password_hash, role=UserRole.AGENT, status=AgentStatus.ONLINE, team_id=tids["retention"]),
    ]

    customer_data = [
        ("Olivia Parker", [{"channel": "telegram", "external_id": "tg_10021", "username": "oliviap"}], ["vip", "returning"], "Prefers concise updates."),
        ("Noah Williams", [{"channel": "webchat", "external_id": "web_20014"}], ["new_customer"], None),
        ("Amira Hassan", [{"channel": "instagram", "external_id": "ig_30118", "username": "amira.h"}], ["social"], "Asked about international delivery."),
        ("Ethan Brooks", [{"channel": "whatsapp", "external_id": "wa_40077"}], ["billing"], None),
        ("Zeynep Kaya", [{"channel": "telegram", "external_id": "tg_10089", "username": "zeynepk"}], ["at_risk"], "Previous delivery complaint."),
        ("Lucas Martin", [{"channel": "webchat", "external_id": "web_20061"}], ["prospect"], None),
    ]
    customers = [Customer(id=cids[i], name=n, channel_identities=ident, tags=tags, notes=notes)
                 for i, (n, ident, tags, notes) in enumerate(customer_data)]

    # customer index, channel, status, priority, team, assignee, intent,
    # sentiment, age in hours, and message history (sender, direction, text, age).
    specs = [
        (0,"telegram",ConversationStatus.OPEN,ConversationPriority.HIGH,"support","sara","order_status",.35,1.2,[("customer","in","Hi, could you tell me where my order is?",1.2),("agent","out","I’m checking the latest tracking update now.",1.0),("customer","in","The tracking page has not changed since yesterday.",.2)]),
        (1,"webchat",ConversationStatus.OPEN,ConversationPriority.NORMAL,"sales","michael","sales_inquiry",.72,.8,[("customer","in","What is the difference between Pro and Business plans?",.8),("agent","out","Business adds team management and priority support.",.6)]),
        (2,"instagram",ConversationStatus.PENDING,ConversationPriority.HIGH,"support","sara","delivery",.18,5,[("customer","in","Do you deliver to Ankara?",5),("agent","out","Yes. I can check the estimated delivery date.",4.7)]),
        (3,"whatsapp",ConversationStatus.OPEN,ConversationPriority.URGENT,"retention","leyla","complaint",-.82,.3,[("customer","in","I was charged twice. This is unacceptable.",.3),("agent","out","I’m sorry. I’m reviewing the duplicate charge now.",.15)]),
        (4,"telegram",ConversationStatus.RESOLVED,ConversationPriority.NORMAL,"retention","leyla","cancellation",.12,30,[("customer","in","I want to cancel my subscription.",30),("agent","out","May I ask what prompted your decision?",29.8),("customer","in","I no longer need the service.",29.5),("agent","out","Your subscription has been cancelled.",29.2)]),
        (5,"webchat",ConversationStatus.OPEN,ConversationPriority.LOW,"sales","michael","product_question",.61,2,[("customer","in","Does the starter plan include API access?",2)]),
        (0,"telegram",ConversationStatus.PENDING,ConversationPriority.NORMAL,"support",None,"refund",-.25,12,[("customer","in","When should I expect the refund for my return?",12),("bot","out","I’m checking whether an agent needs to review this.",11.9)]),
        (2,"instagram",ConversationStatus.RESOLVED,ConversationPriority.LOW,"support","sara","availability",.8,48,[("customer","in","Is the blue jacket available in medium?",48),("agent","out","Yes, the blue jacket is available in medium.",47.8),("customer","in","Perfect, thank you!",47.5)]),
    ]

    conversations, messages, conv_ids = [], [], []
    for i, row in enumerate(specs, start=1):
        ci, channel, status, priority, team, assignee, intent, sentiment, age, history = row
        conv_id = _id(f"conversation-{i}")
        conv_ids.append(conv_id)
        last_at = now - timedelta(hours=history[-1][3])
        conversations.append(Conversation(
            id=conv_id, customer_id=cids[ci], channel=channel, status=status,
            priority=priority, team_id=tids[team],
            assignee_id=uids[assignee] if assignee else None,
            tags=["demo", intent], intent=intent, sentiment=sentiment,
            last_message_at=last_at,
            resolved_at=last_at if status == ConversationStatus.RESOLVED else None,
            created_at=now - timedelta(hours=age),
        ))
        for j, (sender, direction, content, hours) in enumerate(history, start=1):
            messages.append(Message(
                id=_id(f"conversation-{i}-message-{j}"), conversation_id=conv_id,
                direction=MessageDirection(direction), sender_type=MessageSenderType(sender),
                content=content, content_type="text", ai_meta={},
                created_at=now - timedelta(hours=hours),
            ))

    rules = [
        AutomationRule(id=_id("rule-welcome"), name="Welcome new conversations", enabled=True,
            trigger="message_received", conditions={"is_first_message": True},
            actions=[{"type":"add_tag","value":"new"},{"type":"send_auto_reply","value":"Thanks for contacting us. An agent will be with you shortly."}], execution_order=10),
        AutomationRule(id=_id("rule-negative"), name="Escalate negative sentiment", enabled=True,
            trigger="sentiment_negative", conditions={"sentiment_below":-.5},
            actions=[{"type":"set_priority","value":"urgent"},{"type":"escalate_to_human"}], execution_order=20),
        AutomationRule(id=_id("rule-sales"), name="Route sales questions", enabled=True,
            trigger="keyword_match", conditions={"keywords":["pricing","demo","business plan"]},
            actions=[{"type":"assign_to_team","value":str(tids["sales"])}], execution_order=30),
    ]
    logs = [
        AutomationLog(id=_id("log-welcome"), rule_id=_id("rule-welcome"), conversation_id=conv_ids[0],
            succeeded=True, details={"trigger":"message_received","actions_executed":["add_tag","send_auto_reply"]}, created_at=now-timedelta(hours=1)),
        AutomationLog(id=_id("log-negative"), rule_id=_id("rule-negative"), conversation_id=conv_ids[3],
            succeeded=True, details={"trigger":"sentiment_negative","actions_executed":["set_priority","escalate_to_human"]}, created_at=now-timedelta(minutes=18)),
    ]
    return {"teams":teams,"users":users,"customers":customers,"conversations":conversations,
            "messages":messages,"automation_rules":rules,"automation_logs":logs}


async def seed_demo_data() -> dict[str, int]:
    password_hash = PasswordHash.recommended().hash(_DEMO_PASSWORD)
    records = build_demo_records(password_hash)
    async with AsyncSessionLocal() as session:
        for group in records.values():
            for record in group:
                await session.merge(record)
        await session.commit()
    return {name: len(items) for name, items in records.items()}


async def main() -> None:
    try:
        counts = await seed_demo_data()
        print("UnifiedDesk demo data seeded successfully.")
        for name, count in counts.items():
            print(f"  {name}: {count}")
        print("\nDemo accounts (shared local password):")
        print(f"  admin@unifieddesk.demo / {_DEMO_PASSWORD}")
        print("  supervisor@unifieddesk.demo, sara@unifieddesk.demo")
        print("  michael@unifieddesk.demo, leyla@unifieddesk.demo")
        print("Set UNIFIEDDESK_DEMO_PASSWORD to override the local demo password.")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
