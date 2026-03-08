"""Tests for pilot baseline metrics helpers."""

from app.pilot_metrics import (
    RequestResult,
    compare_to_baseline,
    evaluate_delta_gate,
    summarize_duplicate_clusters,
    summarize_results,
)


def test_summarize_results_computes_failure_and_latency_stats():
    """Summary computes failure rate and latency percentiles from request results."""
    results = [
        RequestResult("/ingest/file", True, 10.0, 200, 2),
        RequestResult("/ingest/file", True, 30.0, 200, 4),
        RequestResult("/webhook", False, 50.0, 500, 0),
    ]

    summary = summarize_results(results)

    assert summary["total_requests"] == 3
    assert summary["successful_requests"] == 2
    assert summary["failed_requests"] == 1
    assert summary["failure_rate_percent"] == 33.33
    assert summary["latency_ms"]["avg"] == 30.0
    assert summary["ingest_chunk_counts"]["avg"] == 3


def test_compare_to_baseline_returns_expected_deltas():
    """Delta comparison reports current-minus-baseline values for key metrics."""
    baseline = {
        "failure_rate_percent": 10.0,
        "latency_ms": {"avg": 100.0},
        "ingest_chunk_counts": {"avg": 5.0},
        "duplicate_clusters": {
            "cluster_count": 10,
            "top_cluster_occurrences": 4,
            "cross_repo_cluster_percent": 70.0,
        },
    }
    current = {
        "failure_rate_percent": 8.0,
        "latency_ms": {"avg": 90.0},
        "ingest_chunk_counts": {"avg": 6.0},
        "duplicate_clusters": {
            "cluster_count": 12,
            "top_cluster_occurrences": 5,
            "cross_repo_cluster_percent": 75.0,
        },
    }

    delta = compare_to_baseline(current, baseline)

    assert delta["failure_rate_delta"] == -2.0
    assert delta["avg_latency_ms_delta"] == -10.0
    assert delta["avg_chunk_count_delta"] == 1.0
    assert delta["duplicate_cluster_count_delta"] == 2.0
    assert delta["top_duplicate_occurrences_delta"] == 1.0
    assert delta["duplicate_cross_repo_percent_delta"] == 5.0


def test_evaluate_delta_gate_passes_and_fails_expected_checks():
    """Gate evaluation marks pass/fail using configured delta thresholds."""
    gate_config = {
        "max_failure_rate_delta": 1.0,
        "max_avg_latency_ms_delta": 50.0,
        "min_avg_chunk_count_delta": -1.0,
        "min_duplicate_cluster_count_delta": 0.0,
        "min_duplicate_cross_repo_percent_delta": -2.0,
        "min_top_duplicate_occurrences_delta": 0.0,
    }

    passing_delta = {
        "failure_rate_delta": 0.5,
        "avg_latency_ms_delta": 10.0,
        "avg_chunk_count_delta": 0.0,
        "duplicate_cluster_count_delta": 1.0,
        "duplicate_cross_repo_percent_delta": 0.0,
        "top_duplicate_occurrences_delta": 0.0,
    }
    passing = evaluate_delta_gate(passing_delta, gate_config)
    assert passing["passed"] is True

    failing_delta = {
        "failure_rate_delta": 2.0,
        "avg_latency_ms_delta": 10.0,
        "avg_chunk_count_delta": -2.0,
        "duplicate_cluster_count_delta": -1.0,
        "duplicate_cross_repo_percent_delta": -3.0,
        "top_duplicate_occurrences_delta": -1.0,
    }
    failing = evaluate_delta_gate(failing_delta, gate_config)
    assert failing["passed"] is False
    assert failing["checks"]["failure_rate_delta"]["passed"] is False
    assert failing["checks"]["avg_chunk_count_delta"]["passed"] is False
    assert failing["checks"]["duplicate_cluster_count_delta"]["passed"] is False
    assert (
        failing["checks"]["duplicate_cross_repo_percent_delta"]["passed"]
        is False
    )
    assert failing["checks"]["top_duplicate_occurrences_delta"]["passed"] is False


def test_summarize_duplicate_clusters_returns_expected_stability_metrics():
    """Duplicate cluster summary reports count, top size, and cross-repo ratio."""
    clusters = [
        {"content_hash": "a", "occurrences": 4, "repo_count": 2},
        {"content_hash": "b", "occurrences": 2, "repo_count": 1},
    ]

    summary = summarize_duplicate_clusters(clusters)

    assert summary["cluster_count"] == 2
    assert summary["top_cluster_occurrences"] == 4
    assert summary["cross_repo_cluster_percent"] == 50.0
