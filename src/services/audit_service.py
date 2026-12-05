from src.engine.policy_engine import PolicyEngine
from src.services.audit_repository import (
    AuditRepository,
    DuplicateCallConflict,
)
from src.models.schemas import (
    CallRecord,
    AuditResult,
    MetricsResponse,
)


class AuditService:
    """
    Coordinates policy evaluation, risk assessment
    and persistent storage.
    """

    def __init__(
        self,
        engine: PolicyEngine | None = None,
        repository: AuditRepository | None = None,
    ):
        self.engine = engine or PolicyEngine()
        self.repository = repository or AuditRepository()

    def audit_call(self, call: CallRecord) -> AuditResult:
        result = self.engine.audit(call)

        saved_result, _ = self.repository.save_if_absent(
            call,
            result,
        )

        return saved_result

    def audit_batch(
        self,
        calls: list[CallRecord],
    ) -> list[AuditResult]:

        if len(calls) > 1000:
            raise ValueError("Batch limit is 1000 calls.")

        return [
            self.audit_call(call)
            for call in calls
        ]

    def get_audit(self, call_id: str) -> AuditResult | None:
        return self.repository.get(call_id)

    def get_metrics(self) -> MetricsResponse:
        return self.repository.metrics()