from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.automation import AutomationRuleCreate
from app.services.automation_service import rule_matches
from app.services.routing_service import RoutingStrategy


def make_rule(trigger: str, conditions: dict) -> SimpleNamespace:
    return SimpleNamespace(trigger=trigger, conditions=conditions)


def test_keyword_rule_matches_case_insensitively() -> None:
    rule = make_rule("keyword_match", {"keywords": ["pricing", "demo"]})

    assert rule_matches(
        rule, trigger="keyword_match", content="Can I book a DEMO?", sentiment=None
    )
    assert not rule_matches(
        rule, trigger="keyword_match", content="I need support", sentiment=None
    )


def test_negative_sentiment_uses_configured_threshold() -> None:
    rule = make_rule("sentiment_negative", {"sentiment_below": -0.6})

    assert rule_matches(
        rule,
        trigger="sentiment_negative",
        content="This is frustrating",
        sentiment=-0.8,
    )
    assert not rule_matches(
        rule,
        trigger="sentiment_negative",
        content="This is fine",
        sentiment=-0.2,
    )


def test_first_message_condition_requires_first_message_context() -> None:
    rule = make_rule("message_received", {"is_first_message": True})

    assert rule_matches(
        rule,
        trigger="message_received",
        content="Hello",
        sentiment=None,
        is_first_message=True,
    )
    assert not rule_matches(
        rule,
        trigger="message_received",
        content="Hello again",
        sentiment=None,
        is_first_message=False,
    )


def test_rule_schema_rejects_unknown_trigger() -> None:
    with pytest.raises(ValidationError):
        AutomationRuleCreate.model_validate(
            {
                "name": "Bad rule",
                "trigger": "made_up_trigger",
                "actions": [{"type": "add_tag", "value": "vip"}],
            }
        )


def test_rule_schema_rejects_unknown_action() -> None:
    with pytest.raises(ValidationError):
        AutomationRuleCreate.model_validate(
            {
                "name": "Bad rule",
                "trigger": "message_received",
                "actions": [{"type": "delete_database"}],
            }
        )


def test_routing_strategy_values_are_explicit() -> None:
    assert RoutingStrategy.ROUND_ROBIN.value == "round_robin"
    assert RoutingStrategy.LEAST_LOADED.value == "least_loaded"
