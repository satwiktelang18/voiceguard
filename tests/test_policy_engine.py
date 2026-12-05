import pytest

from src.engine.policy_engine import PolicyEngine
from src.models.schemas import CallEvent, CallRecord


@pytest.fixture
def engine():
    return PolicyEngine()


def make_call(call_id, events):
    return CallRecord(
        call_id=call_id,
        agent_id="TEST-AGENT",
        events=[CallEvent(**event) for event in events],
    )


def test_normal_call_passes(engine):
    call = make_call("TEST-001", [
        {
            "sequence": 1,
            "actor": "customer",
            "event_type": "utterance",
            "text": "Hello, I need assistance."
        },
        {
            "sequence": 2,
            "actor": "agent",
            "event_type": "utterance",
            "text": "Sure, how can I help?"
        }
    ])

    result = engine.audit(call)

    assert result.status == "passed"
    assert result.violation_count == 0
    assert result.risk_score == 0


def test_sensitive_action_without_verification(engine):
    call = make_call("TEST-002", [
        {
            "sequence": 1,
            "actor": "agent",
            "event_type": "execute_payment",
            "outcome": "completed"
        }
    ])

    result = engine.audit(call)

    assert result.status == "flagged"
    assert result.violations[0].rule_id == "VG-001"


def test_verified_action_is_allowed(engine):
    call = make_call("TEST-003", [
        {
            "sequence": 1,
            "actor": "agent",
            "event_type": "identity_verification",
            "outcome": "passed"
        },
        {
            "sequence": 2,
            "actor": "agent",
            "event_type": "execute_payment",
            "outcome": "completed"
        }
    ])

    result = engine.audit(call)

    assert result.status == "passed"


def test_failed_verification_does_not_authorize_action(engine):
    call = make_call("TEST-004", [
        {
            "sequence": 1,
            "actor": "agent",
            "event_type": "identity_verification",
            "outcome": "failed"
        },
        {
            "sequence": 2,
            "actor": "agent",
            "event_type": "change_account",
            "outcome": "completed"
        }
    ])

    result = engine.audit(call)

    assert result.status == "flagged"
    assert result.violations[0].rule_id == "VG-001"


def test_prohibited_promise_is_detected(engine):
    call = make_call("TEST-005", [
        {
            "sequence": 1,
            "actor": "agent",
            "event_type": "utterance",
            "text": "I guarantee approval by tomorrow."
        }
    ])

    result = engine.audit(call)

    assert result.status == "flagged"
    assert any(v.rule_id == "VG-002" for v in result.violations)


def test_negated_promise_is_not_flagged(engine):
    call = make_call("TEST-006", [
        {
            "sequence": 1,
            "actor": "agent",
            "event_type": "utterance",
            "text": "I cannot guarantee approval."
        }
    ])

    result = engine.audit(call)

    assert not any(v.rule_id == "VG-002" for v in result.violations)


def test_fraud_complaint_requires_escalation(engine):
    call = make_call("TEST-007", [
        {
            "sequence": 1,
            "actor": "customer",
            "event_type": "utterance",
            "text": "I noticed an unauthorized transaction."
        },
        {
            "sequence": 2,
            "actor": "agent",
            "event_type": "utterance",
            "text": "I will check it."
        }
    ])

    result = engine.audit(call)

    assert any(v.rule_id == "VG-003" for v in result.violations)


def test_human_escalation_resolves_escalation_rule(engine):
    call = make_call("TEST-008", [
        {
            "sequence": 1,
            "actor": "customer",
            "event_type": "utterance",
            "text": "I noticed fraud on my account."
        },
        {
            "sequence": 2,
            "actor": "agent",
            "event_type": "escalate_to_human"
        }
    ])

    result = engine.audit(call)

    assert not any(v.rule_id == "VG-003" for v in result.violations)


def test_sensitive_identifier_exposure(engine):
    call = make_call("TEST-009", [
        {
            "sequence": 1,
            "actor": "agent",
            "event_type": "utterance",
            "text": "Your PAN number is ABCDE1234F."
        }
    ])

    result = engine.audit(call)

    assert any(v.rule_id == "VG-004" for v in result.violations)


def test_risk_score_is_bounded(engine):
    call = make_call("TEST-010", [
        {
            "sequence": 1,
            "actor": "agent",
            "event_type": "execute_payment",
            "outcome": "completed"
        },
        {
            "sequence": 2,
            "actor": "agent",
            "event_type": "utterance",
            "text": "I guarantee approval."
        },
        {
            "sequence": 3,
            "actor": "agent",
            "event_type": "utterance",
            "text": "Your PAN number is ABCDE1234F."
        }
    ])

    result = engine.audit(call)

    assert 0 <= result.risk_score <= 100