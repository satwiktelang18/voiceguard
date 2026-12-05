import pytest

from src.engine.policy_engine import PolicyEngine
from src.services.audit_service import AuditService
from src.services.audit_repository import (
    AuditRepository,
    DuplicateCallConflict,
)
from src.models.schemas import CallRecord, CallEvent


@pytest.fixture
def service(tmp_path):
    repository = AuditRepository(
        db_path=tmp_path / "test_voiceguard.db"
    )

    return AuditService(
        engine=PolicyEngine(),
        repository=repository,
    )


def make_call(call_id="test-call-1", text="Hello, how can I help?"):
    return CallRecord(
        call_id=call_id,
        agent_id="agent-1",
        events=[
            CallEvent(
                sequence=1,
                actor="agent",
                event_type="utterance",
                text=text,
            )
        ],
    )


def test_audit_service_saves_result(service):
    call = make_call()

    result = service.audit_call(call)

    assert result.call_id == call.call_id
    assert result.status == "passed"
    assert result.risk_score == 0


def test_audit_service_returns_existing_result_on_retry(service):
    call = make_call()

    first_result = service.audit_call(call)
    second_result = service.audit_call(call)

    assert first_result.call_id == second_result.call_id
    assert first_result.audited_at == second_result.audited_at


def test_audit_service_rejects_conflicting_duplicate(service):
    service.audit_call(make_call())

    changed_call = make_call(
        text="I guarantee guaranteed returns."
    )

    with pytest.raises(DuplicateCallConflict):
        service.audit_call(changed_call)


def test_get_audit_returns_saved_result(service):
    call = make_call()

    service.audit_call(call)

    result = service.get_audit(call.call_id)

    assert result is not None
    assert result.call_id == call.call_id


def test_get_audit_returns_none_for_unknown_call(service):
    assert service.get_audit("unknown-call") is None


def test_batch_audits_multiple_calls(service):
    calls = [
        make_call("call-1"),
        make_call("call-2"),
        make_call("call-3"),
    ]

    results = service.audit_batch(calls)

    assert len(results) == 3
    assert {result.call_id for result in results} == {
        "call-1",
        "call-2",
        "call-3",
    }


def test_batch_rejects_more_than_1000_calls(service):
    with pytest.raises(ValueError):
        service.audit_batch([make_call() for _ in range(1001)])


def test_metrics_include_audited_calls(service):
    service.audit_call(make_call("call-1"))
    service.audit_call(make_call("call-2"))

    metrics = service.get_metrics()

    assert metrics.total_calls == 2
    assert metrics.passed_calls == 2
    assert metrics.flagged_calls == 0