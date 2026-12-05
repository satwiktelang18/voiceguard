# VoiceGuard Performance Benchmark

## Environment

- Platform: macOS 26.6.2 (Apple Silicon, arm64)
- Python: 3.11.0
- Server: Local FastAPI application
- Database: SQLite
- Benchmark client: `scripts/benchmark.py`

## Batch API — 5,000 calls

Each HTTP request contains 50 calls (100 requests total).

| Concurrency | Elapsed time | Throughput (calls/sec) | p50 request latency | p95 request latency | p99 request latency | Failed calls |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4.697 s | 1,064.57 | — | — | — | 0 |
| 4 (run 1) | 4.148 s | 1,205.50 | 57.49 ms | 559.16 ms | 1,401.99 ms | 0 |
| 4 (run 2) | 4.415 s | 1,132.50 | 52.01 ms | 819.60 ms | 1,605.73 ms | 0 |
| 8 | 4.510 s | 1,108.63 | 195.55 ms | 1,022.94 ms | 1,985.33 ms | 0 |

## Single-call API — 1,000 calls

| Concurrency | Elapsed time | Throughput (calls/sec) | p50 latency | p95 latency | p99 latency | Failed calls |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2.781 s | 359.55 | 2.52 ms | 3.67 ms | 6.27 ms | 0 |
| 4 | 1.452 s | 688.85 | 3.55 ms | 13.09 ms | 41.32 ms | 0 |

## Reproduction

Run the FastAPI server:

```bash
uvicorn src.main:app
```

Run benchmarks in another terminal:

```bash
python scripts/benchmark.py --mode batch --calls 5000 --batch-size 50 --concurrency 1
python scripts/benchmark.py --mode batch --calls 5000 --batch-size 50 --concurrency 4
python scripts/benchmark.py --mode batch --calls 5000 --batch-size 50 --concurrency 8

python scripts/benchmark.py --mode single --calls 1000 --concurrency 1
python scripts/benchmark.py --mode single --calls 1000 --concurrency 4
```

## Observations

- All recorded benchmark runs completed with zero failed calls and zero failed requests.
- Single-call throughput increased from approximately 360 calls/sec at concurrency 1 to approximately 689 calls/sec at concurrency 4.
- Batch throughput remained around 1,065–1,206 calls/sec in the 5,000-call tests.
- Increasing batch concurrency to 8 did not improve throughput over the best concurrency-4 run and resulted in higher request latency.
- Concurrency 4 appears to offer a reasonable local throughput/latency trade-off in these tests.

## Limitations

- These are local development-machine measurements, not production load-test results.
- Batch latency percentiles measure the HTTP request containing up to 50 calls, not individual call-processing latency.
- Latency can vary with local machine load, database state, and concurrent requests.
- These results do not establish production readiness or prove support for 100,000 daily calls.
- Production-scale validation would require testing with production-like infrastructure, database configuration, retention policies, and realistic traffic patterns.
