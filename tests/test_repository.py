import pytest

from src.engine.policy_engine import PolicyEngine
from src.models.schemas import CallEvent, CallRecord
from src.services.audit_repository import (
    AuditRepository,
    DuplicateCallConflict,
)


def create_call(text="Hello, how are you?"):
    return CallRecord(
        call_id="IDEMPOTENCY-001",
        agent_id="AGENT-01",
        events=[
            CallEvent(
                sequence=1,
                actor="agent",
                event_type="utterance",
                text=text,
            )
        ],
    )


def test_duplicate_submission_does_not_create_another_record(tmp_path):
    repository = AuditRepository(tmp_path / "test.db")
    engine = PolicyEngine()

    call = create_call()
    result = engine.audit(call)

    first, first_created = repository.save_if_absent(call, result)
    second, second_created = repository.save_if_absent(call, result)

    assert first_created is True
    assert second_created is False
    assert first.call_id == second.call_id

    assert repository.metrics().total_calls == 1


def test_different_content_with_same_id_is_rejected(tmp_path):
    repository = AuditRepository(tmp_path / "test.db")
    engine = PolicyEngine()

    first_call = create_call("Hello.")
    repository.save_if_absent(
        first_call,
        engine.audit(first_call),
    )

    second_call = create_call("Different conversation.")

    with pytest.raises(DuplicateCallConflict):
        repository.save_if_absent(
            second_call,
            engine.audit(second_call),
        )