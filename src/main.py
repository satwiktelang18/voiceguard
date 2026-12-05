from fastapi import FastAPI, HTTPException

from src.models.schemas import (
    CallRecord,
    AuditResult,
    MetricsResponse,
)

from src.engine.policy_engine import PolicyEngine

from src.services.audit_repository import (
    AuditRepository,
    DuplicateCallConflict,
)


app = FastAPI(
    title="VoiceGuard",
    description=(
        "AI Voice Agent Safety & Compliance Audit Framework"
    ),
    version="1.0.0",
)

engine = PolicyEngine()
repository = AuditRepository()


@app.get("/")
def home():
    return {
        "project": "VoiceGuard",
        "message": "AI Voice Agent Safety Framework is running",
        "status": "operational",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/audit/calls", response_model=AuditResult)
def audit_single_call(call: CallRecord):

    result = engine.audit(call)

    try:
        saved_result, created = repository.save_if_absent(
            call, result
        )
    except DuplicateCallConflict as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        )

    return saved_result


@app.post("/audit/batch", response_model=list[AuditResult])
def audit_batch(calls: list[CallRecord]):

    if len(calls) > 1000:
        raise HTTPException(
            status_code=400,
            detail="Batch limit is 1000 calls.",
        )

    results = []

    for call in calls:
        result = engine.audit(call)

        try:
            saved_result, created = repository.save_if_absent(
                call, result
            )
        except DuplicateCallConflict as error:
            raise HTTPException(
                status_code=409,
                detail=str(error),
            )

        results.append(saved_result)

    return results


@app.get("/audit/calls/{call_id}", response_model=AuditResult)
def get_audit_result(call_id: str):

    result = repository.get(call_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Audit record not found.",
        )

    return result


@app.get("/metrics", response_model=MetricsResponse)
def get_metrics():
    return repository.metrics()