import hashlib
import json
import sqlite3

from pathlib import Path

from src.models.schemas import CallRecord, AuditResult, MetricsResponse


class DuplicateCallConflict(Exception):
    pass


class AuditRepository:

    def __init__(self, db_path=None):
        self.db_path = Path(
            db_path or Path.cwd() / "data" / "voiceguard.db"
        )

        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        with sqlite3.connect(self.db_path) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_results (
                    call_id TEXT PRIMARY KEY,
                    request_hash TEXT NOT NULL,
                    result_json TEXT NOT NULL
                )
                """
            )

    def _connect(self):
        return sqlite3.connect(self.db_path, timeout=15)

    def save_if_absent(self, call: CallRecord, result: AuditResult):
        payload = json.dumps(
            call.model_dump(mode="json"),
            sort_keys=True,
            separators=(",", ":"),
        )

        request_hash = hashlib.sha256(
            payload.encode("utf-8")
        ).hexdigest()

        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")

            existing = connection.execute(
                """
                SELECT request_hash, result_json
                FROM audit_results
                WHERE call_id = ?
                """,
                (call.call_id,),
            ).fetchone()

            if existing:
                previous_hash, previous_result = existing

                if previous_hash != request_hash:
                    raise DuplicateCallConflict(
                        "This call_id already exists with different content."
                    )

                return AuditResult.model_validate_json(
                    previous_result
                ), False

            connection.execute(
                """
                INSERT INTO audit_results
                (call_id, request_hash, result_json)
                VALUES (?, ?, ?)
                """,
                (
                    call.call_id,
                    request_hash,
                    result.model_dump_json(),
                ),
            )

            return result, True

    def get(self, call_id: str):
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT result_json
                FROM audit_results
                WHERE call_id = ?
                """,
                (call_id,),
            ).fetchone()

        if not row:
            return None

        return AuditResult.model_validate_json(row[0])

    def metrics(self):
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT result_json FROM audit_results"
            ).fetchall()

        results = [
            AuditResult.model_validate_json(row[0])
            for row in rows
        ]

        rule_counts = {}

        for result in results:
            for violation in result.violations:
                rule_counts[violation.rule_id] = (
                    rule_counts.get(violation.rule_id, 0) + 1
                )

        flagged = sum(
            result.status == "flagged"
            for result in results
        )

        return MetricsResponse(
            total_calls=len(results),
            flagged_calls=flagged,
            passed_calls=len(results) - flagged,
            total_violations=sum(
                result.violation_count for result in results
            ),
            rule_counts=rule_counts,
        )