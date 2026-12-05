
import pytest

from src.engine.invariant_registry import (
    INVARIANTS,
    get_invariant,
    list_invariants,
    create_violation,
)


def test_all_existing_invariants_are_registered():
    assert len(INVARIANTS) == 4


def test_invariant_has_required_metadata():
    rule = get_invariant("VG-001")

    assert rule.rule_id == "VG-001"
    assert rule.severity == "high"
    assert rule.category == "AUTHENTICATION"


def test_unknown_invariant_raises_error():
    with pytest.raises(ValueError):
        get_invariant("VG-999")


def test_create_violation_returns_valid_model():
    violation = create_violation(
        rule_id="VG-004",
        evidence="Detected PAN-like identifier.",
        event_sequence=3,
    )

    assert violation.rule_id == "VG-004"
    assert violation.severity == "critical"
    assert violation.event_sequence == 3


def test_list_invariants_returns_all_rules():
    rules = list_invariants()

    assert len(rules) == 4
    assert all(rule.rule_id.startswith("VG-") for rule in rules)
