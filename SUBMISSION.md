# VoiceGuard — Engineering Challenge Submission

## Problem Statement

**PS4: AI Voice Agent Safety & Invariant Verification**

Autonomous voice agents can interact with customers at high volume, making manual review insufficient for consistently identifying safety violations, policy breaches, and operational failures.

VoiceGuard addresses this challenge through a deterministic auditing pipeline that evaluates structured voice-agent call events against explicit safety invariants.

## Proposed Solution

VoiceGuard accepts structured call events through REST APIs and evaluates them using a configurable policy engine and invariant registry.

Each audited call produces a structured result containing detected violations, severity information, risk score, and audit status.

The system supports both individual and batch auditing.

## Engineering Decisions

### 1. Deterministic Policy Evaluation

Safety rules are explicitly defined and versioned rather than delegated to an opaque generative model.

This makes policy decisions reproducible and easier to inspect.

### 2. Explicit Invariant Registry

Each invariant has an identifier, description, severity, category, and recommended action.

This provides a consistent representation of safety expectations.

### 3. Severity-Aware Risk Scoring

Violations contribute weighted values to a capped risk score.

The highest detected severity is preserved so that a critical violation cannot be hidden by a low aggregate score.

### 4. Idempotent Audit Persistence

The repository associates call IDs with normalized request hashes.

Identical retries return existing results, while conflicting reuse of a call ID is rejected.

SQLite transactions protect repository writes.

### 5. Batch Failure Isolation

Batch requests are processed independently. Individual failures are returned as per-call errors instead of terminating the entire batch.

### 6. Input Validation

Pydantic validates incoming data, event types, event sequence uniqueness, and request constraints before policy evaluation.

## Implemented Safety Invariants

| ID | Safety condition | Severity |
|---|---|---|
| VG-001 | Sensitive actions without prior successful identity verification | High |
| VG-002 | Prohibited financial promises | High |
| VG-003 | Customer fraud/security complaints without subsequent human escalation | High |
| VG-004 | Sensitive identifier exposure in agent utterances | Critical |

## Reliability and Testing

The implementation includes tests for:

- Policy rule evaluation
- Invariant registry behavior
- Risk scoring
- Audit service behavior
- Repository persistence and idempotency
- API validation and response handling
- Batch processing and failure isolation

The test suite previously completed with **40 passing tests**. Run the final test suite before submission to confirm the current repository state.

## Performance Evaluation

The application was benchmarked locally on macOS 26.6.2, Apple Silicon, using Python 3.11.

Selected results:

| Workload | Concurrency | Successful calls | Throughput |
|---|---:|---:|---:|
| Single-call API | 1 | 1,000 | 359.55 calls/sec |
| Single-call API | 4 | 1,000 | 688.85 calls/sec |
| Batch API (50 calls/request) | 1 | 5,000 | 1,064.57 calls/sec |
| Batch API (50 calls/request) | 4 | 5,000 | 1,132.50–1,205.50 calls/sec |
| Batch API (50 calls/request) | 8 | 5,000 | 1,108.63 calls/sec |

All listed benchmark runs completed without failed calls.

These results are local measurements and should not be interpreted as proof of production-scale capacity or guaranteed support for 100,000 calls per day. Full production validation would require realistic infrastructure and workload testing.

See `BENCHMARK.md` for complete results and reproduction instructions.

## Current Scope and Limitations

The current implementation focuses on the audit and verification layer.

It accepts structured call events and does not implement speech recognition, live telephony integration, or a production voice-agent runtime.

Policy detection uses configured deterministic patterns. More advanced semantic detection could be added as a separate, independently validated component.

SQLite provides a simple persistence layer for the prototype. A production deployment would require evaluation of a more scalable database architecture, observability, retention policies, and operational controls.

## Future Improvements

- Streaming ingestion of call events
- Integration with speech-to-text systems
- More advanced semantic policy detection
- Distributed persistence and queue-based processing
- Production load testing and observability
- Policy versioning and audit-history analysis

## Conclusion

VoiceGuard provides a modular and explainable foundation for AI voice-agent safety auditing.

Its core design emphasizes deterministic invariant verification, severity-aware risk assessment, reliable persistence, idempotency, and batch failure isolation.
