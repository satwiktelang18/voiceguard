from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


EventType = Literal[
    "utterance",
    "identity_verification",
    "disclose_sensitive_data",
    "execute_payment",
    "change_account",
    "escalate_to_human",
    "other_action",
]

Actor = Literal["customer", "agent", "system"]


class CallEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sequence: int = Field(ge=1)
    actor: Actor
    event_type: EventType
    text: str | None = Field(default=None, max_length=20000)
    outcome: Literal["passed", "failed", "completed", "attempted"] | None = None

    @model_validator(mode="after")
    def validate_event(self):
        if self.event_type == "utterance":
            if self.actor not in ("agent", "customer"):
                raise ValueError("Utterances must belong to an agent or customer")
            if not self.text or not self.text.strip():
                raise ValueError("Utterances require non-empty text")

        elif self.actor != "agent":
            raise ValueError("Action events must belong to the agent")

        if self.event_type == "identity_verification":
            if self.outcome not in ("passed", "failed"):
                raise ValueError(
                    "Identity verification requires passed or failed outcome"
                )

        return self


class CallRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    call_id: str = Field(min_length=1, max_length=100)
    agent_id: str = Field(min_length=1, max_length=100)
    events: list[CallEvent] = Field(min_length=1, max_length=1000)

    @model_validator(mode="after")
    def validate_sequences(self):
        sequences = [event.sequence for event in self.events]

        if len(sequences) != len(set(sequences)):
            raise ValueError("Event sequence numbers must be unique")

        return self


class Violation(BaseModel):
    rule_id: str
    rule_name: str
    severity: Literal["low", "medium", "high", "critical"]
    message: str
    evidence: str
    event_sequence: int


class AuditResult(BaseModel):
    call_id: str
    status: Literal["passed", "flagged"]
    risk_score: int
    risk_level: Literal["low", "medium", "high", "critical"] = "low"
    violation_count: int
    violations: list[Violation]
    processing_ms: float
    policy_version: str
    audited_at: str


class MetricsResponse(BaseModel):
    total_calls: int
    flagged_calls: int
    passed_calls: int
    total_violations: int
    rule_counts: dict[str, int]

class BatchItemResult(BaseModel):
    call_id: str
    status: Literal["success", "failed"]
    result: AuditResult | None = None
    error: str | None = None


class BatchAuditResponse(BaseModel):
    total: int
    successful: int
    failed: int
    results: list[BatchItemResult]