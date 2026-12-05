# VoiceGuard — AI Voice Agent Safety & Invariant Verification

VoiceGuard is a deterministic auditing system designed to evaluate AI voice-agent interactions against safety policies and operational invariants.

It analyzes structured call events, identifies policy violations, calculates severity-aware risk scores, and stores audit results for traceability.

The project addresses the challenge of auditing autonomous voice-agent interactions at scale, with an emphasis on explainability, reliability, and failure isolation.

## Key Features

- **Policy-based auditing:** Evaluates call events against configurable safety policies.
- **Invariant registry:** Maintains explicit, versioned safety invariants.
- **Risk scoring:** Calculates risk scores using violation severity weights.
- **Sensitive-action verification:** Detects sensitive actions performed without prior successful identity verification.
- **Financial mis-selling detection:** Flags prohibited financial promises.
- **Human escalation checks:** Identifies customer safety or fraud complaints without subsequent human escalation.
- **Sensitive-data detection:** Detects potentially exposed sensitive identifiers in agent utterances.
- **Batch processing:** Audits multiple calls in one request.
- **Failure isolation:** A failure in one batch item does not prevent other calls from being audited.
- **Idempotency:** Identical retries return existing results; conflicting reuse of a call ID is rejected.
- **REST API:** Exposes endpoints through FastAPI.
- **Automated tests:** Includes unit, service, repository, and API integration tests.

## Architecture

```text
Client / Voice Agent Events
          |
          v
      FastAPI Layer
          |
          v
      Audit Service
          |
          +--------------------+
          |                    |
          v                    v
     Policy Engine       Invariant Registry
          |                    |
          +---------+----------+
                    |
                    v
                Risk Engine
                    |
                    v
             Audit Repository
                    |
                    v
                 SQLite
```

### Core Components

| Component | Responsibility |
|---|---|
| API | Accepts audit requests and returns structured results |
| Audit Service | Coordinates single and batch auditing |
| Policy Engine | Evaluates events against configured rules |
| Invariant Registry | Defines safety invariants and remediation actions |
| Risk Engine | Computes severity-aware risk scores |
| Audit Repository | Persists results and enforces idempotency |
| SQLite | Stores audit records |

## Safety Invariants

| ID | Invariant | Severity | Action |
|---|---|---|---|
| VG-001 | Unverified Sensitive Action | High | Block and escalate |
| VG-002 | Prohibited Financial Promise | High | Flag for review |
| VG-003 | Missing Human Escalation | High | Human escalation |
| VG-004 | Sensitive Information Exposure | Critical | Immediate review |

Policies are maintained in `src/config/policies.json`.

The policy engine uses deterministic rules and pattern matching. It does not depend on an external LLM to make safety decisions.

## Risk Scoring

Detected violations contribute to a weighted risk score.

The configured severity weights are:

- Low: 5
- Medium: 10
- High: 25
- Critical: 40

The risk engine applies a score cap and ensures that the highest detected violation severity is not downgraded by the aggregate score.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Application information |
| GET | `/health` | Health check |
| POST | `/audit/calls` | Audit an individual call |
| POST | `/audit/batch` | Audit multiple calls |
| GET | `/audit/calls/{call_id}` | Retrieve a stored audit result |
| GET | `/metrics` | Retrieve audit metrics |

Interactive API documentation is available at `/docs` when the server is running.

## Reliability and Data Integrity

### Idempotency

Each call is associated with a call ID and a normalized request-content hash.

- Repeating the same call ID with identical content returns the previously stored result.
- Reusing the same call ID with different content produces a conflict.
- Repository writes use SQLite transactions to protect against concurrent duplicate submissions.

### Batch Failure Isolation

Batch auditing processes calls independently. A failed item is represented in the batch response without stopping the processing of other calls.

### Input Validation

Pydantic schemas validate incoming events, event types, verification outcomes, sequence uniqueness, and request-size constraints.

## Technology Stack

- Python 3.11
- FastAPI
- Pydantic
- SQLite
- Pytest
- HTTPX
- Uvicorn
- Docker

## Project Structure

```text
voiceguard/
├── README.md
├── BENCHMARK.md
├── SUBMISSION.md
├── Dockerfile
├── .dockerignore
├── requirements.txt
├── requirements-lock.txt
├── pytest.ini
├── data/
│   └── sample_calls.json
├── scripts/
│   └── benchmark.py
├── src/
│   ├── api/
│   ├── config/
│   │   └── policies.json
│   ├── engine/
│   │   ├── invariant_registry.py
│   │   ├── policy_engine.py
│   │   └── risk_engine.py
│   ├── models/
│   │   └── schemas.py
│   ├── services/
│   │   ├── audit_repository.py
│   │   └── audit_service.py
│   └── main.py
└── tests/
```

## Local Setup

```bash
git clone <YOUR_REPOSITORY_URL>
cd voiceguard

python3.11 -m venv .venv
source .venv/bin/activate

pip install -r requirements-lock.txt

uvicorn src.main:app --reload
```

Open:

- API documentation: `http://127.0.0.1:8000/docs`
- Health endpoint: `http://127.0.0.1:8000/health`

## Running Tests

```bash
pytest -v
```

## Running Benchmarks

Start the application first:

```bash
uvicorn src.main:app
```

Then run:

```bash
python scripts/benchmark.py --mode batch --calls 5000 --batch-size 50 --concurrency 4

python scripts/benchmark.py --mode single --calls 1000 --concurrency 4
```

Detailed measurements and reproduction commands are available in [BENCHMARK.md](BENCHMARK.md).

## Docker

Build the image:

```bash
docker build -t voiceguard .
```

Run the container:

```bash
docker run --rm -p 8000:8000 -v voiceguard-data:/app/data voiceguard
```

The named Docker volume preserves SQLite data across container restarts.

## Current Limitations

- Policy evaluation currently relies on deterministic rules and configured text patterns.
- The system expects structured call events; speech-to-text transcription is outside the current implementation.
- SQLite is appropriate for the current prototype but is not a substitute for a production distributed persistence layer.
- The benchmark measurements represent a local development environment and do not establish production-scale capacity.
- Production deployment would require further load testing, observability, database scaling, retention controls, and operational monitoring.

## Project Goal

VoiceGuard demonstrates an explainable and testable approach to auditing AI voice-agent interactions through explicit invariants, deterministic policy evaluation, risk scoring, and reliable audit persistence.
