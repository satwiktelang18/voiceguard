
import pytest
from fastapi.testclient import TestClient

import src.main as main
from src.models.schemas import CallRecord
from src.services.audit_service import AuditService
from src.services.audit_repository import AuditRepository


@pytest.fixture
def api_service(tmp_path, monkeypatch):
    repository = AuditRepository(tmp_path / "api_test.db")
    service = AuditService(repository=repository)

    monkeypatch.setattr(main, "audit_service", service)

    return service


@pytest.fixture
def client(api_service):
    return TestClient(main.app)


def make_payload(
    call_id,
    agent_id="agent-001",
    text="Hello, how can I help you today?",
):
    return {
        "call_id": call_id,
        "agent_id": agent_id,
        "events": [
            {
                "sequence": 1,
                "actor": "agent",
                "event_type": "utterance",
                "text": text,
            }
        ],
    }


def test_root_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["name"] == "VoiceGuard"
    assert response.json()["status"] == "running"


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_single_call_audit_and_retrieval(client):
    payload = make_payload("api-single-001")

    audit_response = client.post("/audit/calls", json=payload)

    assert audit_response.status_code == 200
    assert audit_response.json()["call_id"] == "api-single-001"
    assert audit_response.json()["status"] == "passed"

    get_response = client.get("/audit/calls/api-single-001")

    assert get_response.status_code == 200
    assert get_response.json()["call_id"] == "api-single-001"


def test_duplicate_call_with_different_content_returns_409(client):
    first_payload = make_payload("api-duplicate-001")

    first_response = client.post(
        "/audit/calls",
        json=first_payload,
    )

    assert first_response.status_code == 200

    conflicting_payload = make_payload(
        "api-duplicate-001",
        agent_id="different-agent",
        text="Different call content.",
    )

    second_response = client.post(
        "/audit/calls",
        json=conflicting_payload,
    )

    assert second_response.status_code == 409


def test_batch_endpoint_isolates_duplicate_failure(client, api_service):
    # Pre-save a call to create a duplicate ID conflict.
    existing_call = CallRecord.model_validate(
        make_payload("batch-duplicate-001")
    )

    api_service.audit_call(existing_call)

    batch_payload = [
        make_payload("batch-new-001"),
        make_payload(
            "batch-duplicate-001",
            agent_id="different-agent",
            text="Conflicting content.",
        ),
        make_payload("batch-new-003"),
    ]

    response = client.post(
        "/audit/batch",
        json=batch_payload,
    )

    assert response.status_code == 200

    body = response.json()

    assert body["total"] == 3
    assert body["successful"] == 2
    assert body["failed"] == 1

    assert [
        item["status"] for item in body["results"]
    ] == ["success", "failed", "success"]

    assert body["results"][1]["call_id"] == "batch-duplicate-001"

    # Confirm calls after the failure were persisted.
    assert client.get("/audit/calls/batch-new-001").status_code == 200
    assert client.get("/audit/calls/batch-new-003").status_code == 200


def test_unknown_call_returns_404(client):
    response = client.get("/audit/calls/does-not-exist")

    assert response.status_code == 404


def test_metrics_endpoint(client):
    client.post(
        "/audit/calls",
        json=make_payload("metrics-call-001"),
    )

    response = client.get("/metrics")

    assert response.status_code == 200

    body = response.json()

    assert body["total_calls"] == 1
    assert body["passed_calls"] == 1
    assert body["flagged_calls"] == 0


def test_invalid_call_payload_returns_422(client):
    invalid_payload = {
        "call_id": "invalid-call",
        "agent_id": "agent-001",
        "events": [],
    }

    response = client.post(
        "/audit/calls",
        json=invalid_payload,
    )

    assert response.status_code == 422
