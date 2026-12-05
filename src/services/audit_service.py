
from src.engine.policy_engine import PolicyEngine
from src.services.audit_repository import (
    AuditRepository,
    DuplicateCallConflict,
)
from src.models.schemas import (
    BatchAuditResponse,
    BatchItemResult,
    CallRecord,
    AuditResult,
    MetricsResponse,
)


class AuditService:
    """
    Coordinates policy evaluation, risk assessment,
    batch processing, and persistent storage.
    """

    def __init__(
        self,
        engine: PolicyEngine | None = None,
        repository: AuditRepository | None = None,
    ):
        self.engine = engine or PolicyEngine()
        self.repository = repository or AuditRepository()

    def audit_call(self, call: CallRecord) -> AuditResult:
        """Audit one call and persist its result."""

        result = self.engine.audit(call)

        saved_result, _ = self.repository.save_if_absent(
            call,
            result,
        )

        return saved_result

    def audit_batch(
        self,
        calls: list[CallRecord],
    ) -> BatchAuditResponse:
        """
        Audit multiple calls independently.

        A failure in one call does not stop the remaining calls.
        Maximum batch size: 1000 calls.
        """

        if len(calls) > 1000:
            raise ValueError("Batch size cannot exceed 1000 calls.")

        results: list[BatchItemResult] = []

        for call in calls:
            try:
                audit_result = self.audit_call(call)

                results.append(
                    BatchItemResult(
                        call_id=call.call_id,
                        status="success",
                        result=audit_result,
                    )
                )

            except DuplicateCallConflict as error:
                results.append(
                    BatchItemResult(
                        call_id=call.call_id,
                        status="failed",
                        error=str(error),
                    )
                )

            except Exception:
                # Keep internal exception details out of API responses.
                results.append(
                    BatchItemResult(
                        call_id=call.call_id,
                        status="failed",
                        error="Audit processing failed.",
                    )
                )

        successful = sum(
            item.status == "success"
            for item in results
        )

        failed = len(results) - successful

        return BatchAuditResponse(
            total=len(results),
            successful=successful,
            failed=failed,
            results=results,
        )

    def get_audit(self, call_id: str) -> AuditResult | None:
        """Retrieve a previously stored audit result."""

        return self.repository.get(call_id)

    def get_metrics(self) -> MetricsResponse:
        """Return aggregate audit metrics."""

        return self.repository.metrics()
