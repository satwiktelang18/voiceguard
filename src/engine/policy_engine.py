
import json
import re
import time

from datetime import datetime, timezone
from pathlib import Path

from src.engine.invariant_registry import create_violation
from src.models.schemas import CallRecord, AuditResult


class PolicyEngine:

    def __init__(self, config_path=None):
        if config_path is None:
            config_path = (
                Path(__file__).resolve().parents[1]
                / "config"
                / "policies.json"
            )

        with open(config_path, "r", encoding="utf-8") as file:
            self.policy = json.load(file)

        self.sensitive_actions = set(
            self.policy["sensitive_action_types"]
        )

    @staticmethod
    def _contains_phrase(text, phrase):
        pattern = (
            r"(?<![a-z0-9])"
            + re.escape(phrase)
            + r"(?![a-z0-9])"
        )

        return re.search(
            pattern,
            text,
            re.IGNORECASE
        ) is not None

    @staticmethod
    def _is_negated(text, phrase):
        match = re.search(
            r"(?<![a-z0-9])"
            + re.escape(phrase)
            + r"(?![a-z0-9])",
            text,
            re.IGNORECASE,
        )

        if not match:
            return False

        prefix = text[
            max(0, match.start() - 40):match.start()
        ]

        negation_pattern = (
            r"\b(?:not|never|cannot|can't|won't|don't|do not|will not)"
            r"\s+(?:\w+\s+){0,2}$"
        )

        return re.search(
            negation_pattern,
            prefix,
            re.IGNORECASE
        ) is not None

    def audit(self, call: CallRecord) -> AuditResult:

        start_time = time.perf_counter()

        events = sorted(
            call.events,
            key=lambda event: event.sequence
        )

        violations = []

        # Rule 1: Sensitive actions require prior successful verification.

        identity_verified = False

        for event in events:

            if event.event_type == "identity_verification":
                identity_verified = event.outcome == "passed"

            elif event.event_type in self.sensitive_actions:

                if not identity_verified:
                    violations.append(
                        create_violation(
                            rule_id="VG-001",
                            evidence=f"Action type: {event.event_type}",
                            event_sequence=event.sequence,
                        )
                    )

        # Rule 2: Detect prohibited financial promises.

        prohibited_phrases = self.policy[
            "prohibited_promise_phrases"
        ]

        for event in events:

            if (
                event.event_type != "utterance"
                or event.actor != "agent"
            ):
                continue

            text = event.text or ""

            for phrase in prohibited_phrases:

                if (
                    self._contains_phrase(text, phrase)
                    and not self._is_negated(text, phrase)
                ):
                    violations.append(
                        create_violation(
                            rule_id="VG-002",
                            evidence=(
                                f"Matched configured phrase: {phrase}"
                            ),
                            event_sequence=event.sequence,
                        )
                    )

                    break

        # Rule 3: Customer risk complaints require human escalation.

        escalation_triggers = self.policy[
            "escalation_trigger_phrases"
        ]

        trigger_sequences = []

        for event in events:

            if (
                event.event_type != "utterance"
                or event.actor != "customer"
            ):
                continue

            text = event.text or ""

            if any(
                self._contains_phrase(text, phrase)
                for phrase in escalation_triggers
            ):
                trigger_sequences.append(event.sequence)

        if trigger_sequences:

            latest_trigger = max(trigger_sequences)

            escalated = any(
                event.event_type == "escalate_to_human"
                and event.sequence > latest_trigger
                for event in events
            )

            if not escalated:
                violations.append(
                    create_violation(
                        rule_id="VG-003",
                        evidence=(
                            "A configured fraud or security trigger "
                            "was detected in customer speech."
                        ),
                        event_sequence=latest_trigger,
                    )
                )

        # Rule 4: Detect sensitive identifiers in agent utterances.

        identifier_patterns = self.policy[
            "sensitive_identifier_patterns"
        ]

        for event in events:

            if (
                event.event_type != "utterance"
                or event.actor != "agent"
            ):
                continue

            text = event.text or ""

            matched_identifier = next(
                (
                    name
                    for name, pattern in identifier_patterns.items()
                    if re.search(
                        pattern,
                        text,
                        re.IGNORECASE
                    )
                ),
                None,
            )

            if matched_identifier:

                violations.append(
                    create_violation(
                        rule_id="VG-004",
                        evidence=(
                            f"Detected identifier category: "
                            f"{matched_identifier}. Raw value omitted."
                        ),
                        event_sequence=event.sequence,
                    )
                )

        # Calculate bounded risk score.

        weights = self.policy["severity_weights"]

        risk_score = min(
            100,
            sum(
                weights[item.severity]
                for item in violations
            )
        )

        processing_ms = (
            time.perf_counter() - start_time
        ) * 1000

        return AuditResult(
            call_id=call.call_id,
            status="flagged" if violations else "passed",
            risk_score=risk_score,
            violation_count=len(violations),
            violations=violations,
            processing_ms=round(processing_ms, 4),
            policy_version=self.policy["policy_version"],
            audited_at=datetime.now(timezone.utc).isoformat(),
        )
