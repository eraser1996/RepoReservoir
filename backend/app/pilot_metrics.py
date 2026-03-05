"""Helpers for pilot baseline measurement and golden dataset comparisons."""

from __future__ import annotations

from dataclasses import dataclass
from statistics import mean


@dataclass
class RequestResult:
    """One measured request outcome for baseline instrumentation."""

    endpoint: str
    ok: bool
    latency_ms: float
    status_code: int
    chunk_count: int = 0


def percentile(values: list[float], pct: float) -> float:
    """Return percentile value using linear interpolation for small samples."""
    if not values:
        return 0.0
    if pct <= 0:
        return min(values)
    if pct >= 100:
        return max(values)

    sorted_values = sorted(values)
    rank = (len(sorted_values) - 1) * (pct / 100.0)
    lower = int(rank)
    upper = min(lower + 1, len(sorted_values) - 1)
    weight = rank - lower
    return sorted_values[lower] * (1.0 - weight) + sorted_values[upper] * weight


def summarize_results(results: list[RequestResult]) -> dict:
    """Build structured baseline metrics for ingest and webhook runs."""
    total = len(results)
    succeeded = sum(1 for result in results if result.ok)
    failed = total - succeeded

    latencies = [result.latency_ms for result in results]
    ingest_chunk_counts = [
        result.chunk_count
        for result in results
        if result.endpoint == "/ingest/file" and result.ok
    ]

    metrics = {
        "total_requests": total,
        "successful_requests": succeeded,
        "failed_requests": failed,
        "failure_rate_percent": round((failed / total) * 100.0, 2) if total else 0.0,
        "latency_ms": {
            "avg": round(mean(latencies), 2) if latencies else 0.0,
            "p50": round(percentile(latencies, 50), 2) if latencies else 0.0,
            "p95": round(percentile(latencies, 95), 2) if latencies else 0.0,
            "max": round(max(latencies), 2) if latencies else 0.0,
        },
        "ingest_chunk_counts": {
            "samples": len(ingest_chunk_counts),
            "avg": round(mean(ingest_chunk_counts), 2) if ingest_chunk_counts else 0.0,
            "min": min(ingest_chunk_counts) if ingest_chunk_counts else 0,
            "max": max(ingest_chunk_counts) if ingest_chunk_counts else 0,
        },
    }
    return metrics


def summarize_duplicate_clusters(clusters: list[dict]) -> dict:
    """Build duplicate-cluster stability metrics from dashboard payload."""
    cluster_count = len(clusters)
    if cluster_count == 0:
        return {
            "cluster_count": 0,
            "top_cluster_occurrences": 0,
            "cross_repo_cluster_percent": 0.0,
        }

    top_cluster_occurrences = max(int(item.get("occurrences", 0)) for item in clusters)
    cross_repo_clusters = sum(
        1 for item in clusters if int(item.get("repo_count", 0)) > 1
    )
    cross_repo_percent = (cross_repo_clusters / cluster_count) * 100.0

    return {
        "cluster_count": cluster_count,
        "top_cluster_occurrences": top_cluster_occurrences,
        "cross_repo_cluster_percent": round(cross_repo_percent, 2),
    }


def compare_to_baseline(current: dict, baseline: dict) -> dict:
    """Return delta metrics to evaluate golden dataset stability."""
    current_failure = float(current.get("failure_rate_percent", 0.0))
    baseline_failure = float(baseline.get("failure_rate_percent", 0.0))

    current_latency = float(current.get("latency_ms", {}).get("avg", 0.0))
    baseline_latency = float(baseline.get("latency_ms", {}).get("avg", 0.0))

    current_chunks = float(current.get("ingest_chunk_counts", {}).get("avg", 0.0))
    baseline_chunks = float(baseline.get("ingest_chunk_counts", {}).get("avg", 0.0))

    current_duplicates = current.get("duplicate_clusters", {})
    baseline_duplicates = baseline.get("duplicate_clusters", {})

    current_cluster_count = float(current_duplicates.get("cluster_count", 0.0))
    baseline_cluster_count = float(baseline_duplicates.get("cluster_count", 0.0))

    current_cross_repo_percent = float(
        current_duplicates.get("cross_repo_cluster_percent", 0.0)
    )
    baseline_cross_repo_percent = float(
        baseline_duplicates.get("cross_repo_cluster_percent", 0.0)
    )

    current_top_occurrences = float(
        current_duplicates.get("top_cluster_occurrences", 0.0)
    )
    baseline_top_occurrences = float(
        baseline_duplicates.get("top_cluster_occurrences", 0.0)
    )

    return {
        "failure_rate_delta": round(current_failure - baseline_failure, 2),
        "avg_latency_ms_delta": round(current_latency - baseline_latency, 2),
        "avg_chunk_count_delta": round(current_chunks - baseline_chunks, 2),
        "duplicate_cluster_count_delta": round(
            current_cluster_count - baseline_cluster_count,
            2,
        ),
        "duplicate_cross_repo_percent_delta": round(
            current_cross_repo_percent - baseline_cross_repo_percent,
            2,
        ),
        "top_duplicate_occurrences_delta": round(
            current_top_occurrences - baseline_top_occurrences,
            2,
        ),
    }


def evaluate_delta_gate(delta: dict, gate_config: dict) -> dict:
    """Evaluate baseline deltas against configured thresholds."""
    checks = {
        "failure_rate_delta": {
            "value": float(delta.get("failure_rate_delta", 0.0)),
            "max_allowed": float(gate_config.get("max_failure_rate_delta", 0.0)),
            "passed": True,
        },
        "avg_latency_ms_delta": {
            "value": float(delta.get("avg_latency_ms_delta", 0.0)),
            "max_allowed": float(gate_config.get("max_avg_latency_ms_delta", 0.0)),
            "passed": True,
        },
        "avg_chunk_count_delta": {
            "value": float(delta.get("avg_chunk_count_delta", 0.0)),
            "min_allowed": float(gate_config.get("min_avg_chunk_count_delta", -999999.0)),
            "passed": True,
        },
        "duplicate_cluster_count_delta": {
            "value": float(delta.get("duplicate_cluster_count_delta", 0.0)),
            "min_allowed": float(
                gate_config.get("min_duplicate_cluster_count_delta", -999999.0)
            ),
            "passed": True,
        },
        "duplicate_cross_repo_percent_delta": {
            "value": float(delta.get("duplicate_cross_repo_percent_delta", 0.0)),
            "min_allowed": float(
                gate_config.get("min_duplicate_cross_repo_percent_delta", -100.0)
            ),
            "passed": True,
        },
        "top_duplicate_occurrences_delta": {
            "value": float(delta.get("top_duplicate_occurrences_delta", 0.0)),
            "min_allowed": float(
                gate_config.get("min_top_duplicate_occurrences_delta", -999999.0)
            ),
            "passed": True,
        },
    }

    checks["failure_rate_delta"]["passed"] = (
        checks["failure_rate_delta"]["value"]
        <= checks["failure_rate_delta"]["max_allowed"]
    )
    checks["avg_latency_ms_delta"]["passed"] = (
        checks["avg_latency_ms_delta"]["value"]
        <= checks["avg_latency_ms_delta"]["max_allowed"]
    )
    checks["avg_chunk_count_delta"]["passed"] = (
        checks["avg_chunk_count_delta"]["value"]
        >= checks["avg_chunk_count_delta"]["min_allowed"]
    )
    checks["duplicate_cluster_count_delta"]["passed"] = (
        checks["duplicate_cluster_count_delta"]["value"]
        >= checks["duplicate_cluster_count_delta"]["min_allowed"]
    )
    checks["duplicate_cross_repo_percent_delta"]["passed"] = (
        checks["duplicate_cross_repo_percent_delta"]["value"]
        >= checks["duplicate_cross_repo_percent_delta"]["min_allowed"]
    )
    checks["top_duplicate_occurrences_delta"]["passed"] = (
        checks["top_duplicate_occurrences_delta"]["value"]
        >= checks["top_duplicate_occurrences_delta"]["min_allowed"]
    )

    passed = all(item["passed"] for item in checks.values())
    return {
        "passed": passed,
        "checks": checks,
    }
