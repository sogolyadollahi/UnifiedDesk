from datetime import UTC, datetime

from app.db.seed import build_demo_records


def test_demo_seed_builds_expected_record_counts() -> None:
    records = build_demo_records("test-hash", now=datetime(2026, 12, 1, tzinfo=UTC))
    assert len(records["teams"]) == 3
    assert len(records["users"]) == 5
    assert len(records["customers"]) == 6
    assert len(records["conversations"]) == 8
    assert len(records["messages"]) >= 15
    assert len(records["automation_rules"]) == 3
    assert len(records["automation_logs"]) == 2


def test_demo_seed_uses_stable_ids() -> None:
    now = datetime(2026, 12, 1, tzinfo=UTC)
    first, second = build_demo_records("hash", now), build_demo_records("hash", now)
    for group in first:
        assert [item.id for item in first[group]] == [item.id for item in second[group]]


def test_demo_seed_foreign_keys_are_consistent() -> None:
    records = build_demo_records("hash", now=datetime(2026, 12, 1, tzinfo=UTC))
    teams = {item.id for item in records["teams"]}
    users = {item.id for item in records["users"]}
    customers = {item.id for item in records["customers"]}
    conversations = {item.id for item in records["conversations"]}
    rules = {item.id for item in records["automation_rules"]}
    assert all(x.team_id is None or x.team_id in teams for x in records["users"])
    assert all(x.customer_id in customers and x.team_id in teams for x in records["conversations"])
    assert all(x.assignee_id is None or x.assignee_id in users for x in records["conversations"])
    assert all(x.conversation_id in conversations for x in records["messages"])
    assert all(x.rule_id in rules and x.conversation_id in conversations for x in records["automation_logs"])
