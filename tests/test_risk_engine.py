import pytest

from src.engine.risk_engine import RiskEngine
from src.engine.invariant_registry import create_violation


@pytest.fixture
def engine():
    return RiskEngine()


def test_empty_violations_have_zero_low_risk(engine):
    result = engine.assess([])

    assert result.score == 0
    assert result.level == "low"


def test_medium_risk_classification(engine):
    from src.models.schemas import Violation

    violations = [
        Violation(
            rule_id="TEST-001",
            rule_name="Medium Test",
            severity="medium",
            message="Test violation",
            evidence="Test evidence",
            event_sequence=1,
        )
    ]

    result = engine.assess(violations)

    assert result.score == 10
    assert result.level == "medium"


def test_critical_violation_cannot_be_downgraded(engine):
    violations = [
        create_violation("VG-004", "Evidence", 1)
    ]

    result = engine.assess(violations)

    assert result.score == 40
    assert result.level == "critical"


def test_risk_score_is_capped_at_100(engine):
    violations = [
        create_violation("VG-004", "Evidence", sequence)
        for sequence in range(1, 5)
    ]

    result = engine.assess(violations)

    assert result.score == 100
    assert result.level == "critical"


def test_high_risk_classification(engine):
    violations = [
        create_violation("VG-001", "Evidence", 1),
        create_violation("VG-002", "Evidence", 2),
    ]

    result = engine.assess(violations)

    assert result.score == 50
    assert result.level == "high"


def test_invalid_weights_are_rejected():
    with pytest.raises(ValueError):
        RiskEngine(
            severity_weights={
                "low": -1,
                "medium": 10,
                "high": 25,
                "critical": 40,
            }
        )