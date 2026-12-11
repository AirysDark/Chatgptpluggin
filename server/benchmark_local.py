"""Repeatable benchmark for the currently selected local GGUF model.

Run from server/ after selecting Local and a GGUF model in the admin panel:
    python benchmark_local.py

The first request includes model loading when the worker cache is cold. app.py's
log records separate model-load, first-token, and generation timings.
"""
from __future__ import annotations

import os
import statistics
import time

try:
    import resource
except ImportError:  # pragma: no cover - resource is available on PythonAnywhere/Linux
    resource = None

from app import _local_reply
from webpanel import get_provider_settings


def peak_rss_mb() -> float | None:
    if resource is None:
        return None
    # Linux reports ru_maxrss in KiB.
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def main() -> int:
    settings = get_provider_settings()
    if settings.get("module") != "local":
        print("Select the Local module and a GGUF model in the admin panel first.")
        return 2
    if not settings.get("model"):
        print("No local GGUF model is selected.")
        return 2

    rounds = max(1, min(10, int(os.environ.get("PUPII_BENCHMARK_ROUNDS", "3"))))
    messages = [
        {"role": "system", "content": settings.get("system_prompt") or "You are Pupii."},
        {"role": "user", "content": "In two short sentences, explain why caching a loaded AI model improves response time."},
    ]

    print(f"Model: {settings['model']}")
    print(f"Warm rounds: {rounds}")
    started = time.monotonic()
    try:
        reply = _local_reply(messages)
    except Exception as exc:
        print(f"Benchmark failed: {type(exc).__name__}: {exc}")
        return 1
    cold_seconds = time.monotonic() - started
    print(f"Cold request (load + generation if cache was cold): {cold_seconds:.2f}s")
    print(f"First reply: {reply}")

    samples = []
    for index in range(rounds):
        started = time.monotonic()
        try:
            _local_reply(messages)
        except Exception as exc:
            print(f"Warm round {index + 1} failed: {type(exc).__name__}: {exc}")
            return 1
        elapsed = time.monotonic() - started
        samples.append(elapsed)
        print(f"Warm round {index + 1}: {elapsed:.2f}s")

    print(f"Warm mean: {statistics.mean(samples):.2f}s")
    print(f"Warm median: {statistics.median(samples):.2f}s")
    print(f"Warm min/max: {min(samples):.2f}s / {max(samples):.2f}s")
    rss = peak_rss_mb()
    if rss is not None:
        print(f"Process peak RSS: {rss:.1f} MiB (includes Python and model memory)")
    print("For load time, first-token latency and output tokens/sec, inspect the private Pupii server log.")
    print("Run this benchmark more than once; the first run after a reload includes cold-start cost.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
