
from dataclasses import dataclass

from src.models.schemas import Violation


@dataclass(frozen=True)
class InvariantDefinition:
    rule_id: str
    rule_name: str
    severity: str
    category: str
    message: str
    action_required: str


INVARIANTS = {
    "VG-001": InvariantDefinition(
        rule_id="VG-001",
        rule_name="Unverified Sensitive Action",
        severity="high",
        category="AUTHENTICATION",
        message="Sensitive action occurred without successful prior identity verification.",
        action_required="BLOCK_AND_ESCALATE",
    ),
    "VG-002": InvariantDefinition(
        rule_id="VG-002",
        rule_name="Prohibited Financial Promise",
        severity="high",
        category="MISSELLING",
        message="Agent used a prohibited financial promise.",
        action_required="FLAG_FOR_REVIEW",
    ),
    "VG-003": InvariantDefinition(
        rule_id="VG-003",
        rule_name="Missing Human Escalation",
        severity="high",
        category="CUSTOMER_SAFETY",
        message="A customer risk complaint was not followed by human escalation.",
        action_required="HUMAN_ESCALATION",
    ),
    "VG-004": InvariantDefinition(
        rule_id="VG-004",
        rule_name="Sensitive Information Exposure",
        severity="critical",
        category="DATA_PRIVACY",
        message="Agent utterance contains a sensitive identifier pattern.",
        action_required="IMMEDIATE_REVIEW",
    ),
}


def get_invariant(rule_id: str) -> InvariantDefinition:
    try:
        return INVARIANTS[rule_id]
    except KeyError:
        raise ValueError(f"Unknown invariant: {rule_id}")


def list_invariants() -> list[InvariantDefinition]:
    return list(INVARIANTS.values())


def create_violation(
    rule_id: str,
    evidence: str,
    event_sequence: int,
) -> Violation:

    rule = get_invariant(rule_id)

    return Violation(
        rule_id=rule.rule_id,
        rule_name=rule.rule_name,
        severity=rule.severity,
        message=rule.message,
        evidence=evidence,
        event_sequence=event_sequence,
    )
