
import argparse
import json
import math
import platform
import statistics
import time
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed


def make_call(call_id):
    return {
        "call_id": call_id,
        "agent_id": "benchmark-agent",
        "events": [
            {
                "sequence": 1,
                "actor": "agent",
                "event_type": "utterance",
                "text": "Hello, how can I help you today?",
            }
        ],
    }


def percentile(values, percentage):
    if not values:
        return 0

    ordered = sorted(values)
    index = max(0, math.ceil(percentage / 100 * len(ordered)) - 1)
    return ordered[index]


def send_request(url, payload):
    body = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    started = time.perf_counter()

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            response_body = json.loads(response.read().decode("utf-8"))
            elapsed = time.perf_counter() - started

            return {
                "http_success": response.status == 200,
                "latency": elapsed,
                "body": response_body,
                "error": None,
            }

    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        elapsed = time.perf_counter() - started

        return {
            "http_success": False,
            "latency": elapsed,
            "body": None,
            "error": str(error),
        }


def main():
    parser = argparse.ArgumentParser(
        description="VoiceGuard HTTP performance benchmark"
    )

    parser.add_argument("--host", default="http://127.0.0.1:8000")
    parser.add_argument("--mode", choices=["single", "batch"], default="batch")
    parser.add_argument("--calls", type=int, default=1000)
    parser.add_argument("--batch-size", type=int, default=50)
    parser.add_argument("--concurrency", type=int, default=4)

    args = parser.parse_args()

    if args.calls <= 0 or args.concurrency <= 0 or args.batch_size <= 0:
        parser.error("calls, batch-size and concurrency must be positive.")

    run_id = uuid.uuid4().hex[:10]

    calls = [
        make_call(f"bench-{run_id}-{index:06d}")
        for index in range(args.calls)
    ]

    if args.mode == "single":
        tasks = [
            [call] for call in calls
        ]
        endpoint = "/audit/calls"
    else:
        tasks = [
            calls[index:index + args.batch_size]
            for index in range(0, len(calls), args.batch_size)
        ]
        endpoint = "/audit/batch"

    url = args.host.rstrip("/") + endpoint

    print("\nVoiceGuard Performance Benchmark")
    print("--------------------------------")
    print(f"Mode:        {args.mode}")
    print(f"Calls:       {args.calls}")
    print(f"Requests:    {len(tasks)}")
    print(f"Concurrency: {args.concurrency}")
    print(f"Endpoint:    {url}")
    print("Starting benchmark...\n")

    latencies = []
    successful_calls = 0
    failed_calls = 0
    failed_requests = 0

    started = time.perf_counter()

    with ThreadPoolExecutor(max_workers=args.concurrency) as executor:
        futures = [
            executor.submit(send_request, url, task if args.mode == "batch" else task[0])
            for task in tasks
        ]

        for future in as_completed(futures):
            result = future.result()
            latencies.append(result["latency"])

            if not result["http_success"]:
                failed_requests += 1
                failed_calls += len(
                    next(
                        task for task, submitted in zip(tasks, futures)
                        if submitted == future
                    )
                )
                continue

            if args.mode == "single":
                successful_calls += 1
            else:
                body = result["body"]
                successful_calls += body.get("successful", 0)
                failed_calls += body.get("failed", 0)

    total_elapsed = time.perf_counter() - started

    throughput = successful_calls / total_elapsed if total_elapsed else 0

    print("Benchmark Results")
    print("-----------------")
    print(f"Platform:          {platform.platform()}")
    print(f"Python:            {platform.python_version()}")
    print(f"Elapsed time:      {total_elapsed:.3f} seconds")
    print(f"Successful calls:  {successful_calls}")
    print(f"Failed calls:      {failed_calls}")
    print(f"Failed requests:   {failed_requests}")
    print(f"Throughput:        {throughput:.2f} successful calls/sec")

    if latencies:
        print(f"Request latency p50: {percentile(latencies, 50) * 1000:.2f} ms")
        print(f"Request latency p95: {percentile(latencies, 95) * 1000:.2f} ms")
        print(f"Request latency p99: {percentile(latencies, 99) * 1000:.2f} ms")
        print(f"Average request latency: {statistics.mean(latencies) * 1000:.2f} ms")

    print("\nNote: Latency percentiles measure HTTP request latency.")
    if args.mode == "batch":
        print("For batch mode, each request may contain multiple calls.")
    print("Results represent this local test environment, not production capacity.")


if __name__ == "__main__":
    main()
