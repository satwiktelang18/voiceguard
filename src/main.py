from fastapi import FastAPI, HTTPException

from src.models.schemas import (
    CallRecord,
    AuditResult,
    MetricsResponse,
)

from src.services.audit_service import AuditService
from src.services.audit_repository import DuplicateCallConflict


app = FastAPI(
    title="VoiceGuard",
    description="AI Voice Agent Safety & Compliance Audit Framework",
    version="1.0.0",
)

audit_service = AuditService()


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

    try:
        return audit_service.audit_call(call)

    except DuplicateCallConflict as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        )


@app.post("/audit/batch", response_model=list[AuditResult])
def audit_batch(calls: list[CallRecord]):

    try:
        return audit_service.audit_batch(calls)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except DuplicateCallConflict as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        )


@app.get("/audit/calls/{call_id}", response_model=AuditResult)
def get_audit_result(call_id: str):

    result = audit_service.get_audit(call_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Audit record not found.",
        )

    return result


@app.get("/metrics", response_model=MetricsResponse)
def get_metrics():
    return audit_service.get_metrics()