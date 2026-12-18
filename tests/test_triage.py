"""Unit tests for Milestone M4: Ticket triage (R19-R23)."""

import json

import pytest

from copilot.cli import main as cli_main
from copilot.triage import TicketTriage, apply_priority_rules, triage_message
from tests.fakes import FakeChatModel


def test_R19_triage_message_calls_structured_output_once() -> None:
    """triage_message calls model.with_structured_output(TicketTriage) once."""
    scripted = TicketTriage(
        category="delivery_problem",
        priority="normal",
        language="roman_urdu",
        order_id="QB-1017",
        summary="Order QB-1017 delayed by 3 hours",
        needs_human=False,
    )
    fake = FakeChatModel(responses=[scripted])

    result = triage_message("Mera order QB 1017 abhi tak nahi aaya", fake)
    assert isinstance(result, TicketTriage)
    assert result.category == "delivery_problem"
    assert result.language == "roman_urdu"
    assert result.order_id == "QB-1017"
    assert len(fake.received_messages) == 1


def test_R20_order_id_extracted_and_normalized() -> None:
    """apply_priority_rules normalizes AI order_id or extracts it from customer text."""
    missed = TicketTriage(
        category="order_status",
        priority="low",
        language="english",
        order_id=None,
        summary="Customer asks about order",
        needs_human=False,
    )
    fixed = apply_priority_rules(missed, "Where is my order #qb 1017?")
    assert fixed.order_id == "QB-1017"

    unformatted = TicketTriage(
        category="order_status",
        priority="low",
        language="english",
        order_id="qb1005",
        summary="Order check",
        needs_human=False,
    )
    normalized = apply_priority_rules(unformatted, "Check qb1005")
    assert normalized.order_id == "QB-1005"


def test_R21a_safety_word_escalates_to_urgent_and_human() -> None:
    """Safety keywords escalate priority to urgent and set needs_human=True."""
    base = TicketTriage(
        category="complaint",
        priority="low",
        language="english",
        order_id="QB-1003",
        summary="Kettle issue",
        needs_human=False,
    )
    escalated = apply_priority_rules(base, "The kettle gave a shock and there was smoke!")
    assert escalated.priority == "urgent"
    assert escalated.needs_human is True


def test_R21b_partial_word_shocked_does_not_escalate() -> None:
    """Partial words like 'shocked' do not trigger whole-word safety escalation."""
    base = TicketTriage(
        category="product_question",
        priority="low",
        language="english",
        order_id=None,
        summary="Customer surprised by price",
        needs_human=False,
    )
    unchanged = apply_priority_rules(base, "I was shocked by the price of rice!")
    assert unchanged.priority == "low"
    assert unchanged.needs_human is False


def test_R22_legal_or_social_escalates_to_at_least_high() -> None:
    """Legal/social-media words escalate to at least high without downgrading urgent."""
    normal_triage = TicketTriage(
        category="complaint",
        priority="normal",
        language="mixed",
        order_id="QB-1013",
        summary="Customer unhappy",
        needs_human=False,
    )
    high_res = apply_priority_rules(normal_triage, "I will post on Facebook and call my wakeel")
    assert high_res.priority == "high"
    assert high_res.needs_human is True

    urgent_triage = normal_triage.model_copy(update={"priority": "urgent"})
    still_urgent = apply_priority_rules(urgent_triage, "There was fire and I will go to court")
    assert still_urgent.priority == "urgent"
    assert still_urgent.needs_human is True


def test_R23_summary_single_line_max_120_chars() -> None:
    """Summary is collapsed to a single line and truncated to at most 120 characters."""
    long_multiline = "Line one\nLine two " + ("x" * 150)
    base = TicketTriage(
        category="other",
        priority="low",
        language="english",
        order_id=None,
        summary=long_multiline,
        needs_human=False,
    )
    cleaned = apply_priority_rules(base, "Hello")
    assert "\n" not in cleaned.summary
    assert len(cleaned.summary) <= 120


def test_R19_cli_triage_command(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """CLI triage command prints structured JSON output using injected/mocked model."""
    scripted = TicketTriage(
        category="product_question",
        priority="low",
        language="english",
        order_id=None,
        summary="Asks about basmati rice",
        needs_human=False,
    )
    fake = FakeChatModel(responses=[scripted])
    monkeypatch.setattr("copilot.cli.get_model", lambda: fake)

    code = cli_main(["triage", "Do you have basmati rice?"])
    out = capsys.readouterr().out
    assert code == 0
    parsed = json.loads(out)
    assert parsed["category"] == "product_question"
    assert parsed["priority"] == "low"
