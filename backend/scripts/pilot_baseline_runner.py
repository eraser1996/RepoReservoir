"""Run baseline and golden dataset instrumentation against ReservoirAI endpoints."""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import sys
import time
from pathlib import Path

import httpx

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.pilot_metrics import (
    RequestResult,
    compare_to_baseline,
    evaluate_delta_gate,
    summarize_duplicate_clusters,
    summarize_results,
)


def load_json(path: str) -> dict:
    """Load JSON file into a dictionary."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sign_webhook_payload(secret: str, payload_bytes: bytes) -> str:
    """Create GitHub-compatible SHA-256 signature for webhook replay."""
    digest = hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256)
    return f"sha256={digest.hexdigest()}"


def run_ingest_case(client: httpx.Client, api_base: str, case: dict) -> RequestResult:
    """Execute one POST /ingest/file call and measure latency and chunk count."""
    url = f"{api_base.rstrip('/')}/ingest/file"
    started = time.perf_counter()
    response = client.post(url, json=case, timeout=30)
    elapsed_ms = (time.perf_counter() - started) * 1000.0

    chunk_count = 0
    if response.status_code == 200:
        body = response.json()
        chunk_count = len(body.get("chunk_ids", []))

    return RequestResult(
        endpoint="/ingest/file",
        ok=response.status_code == 200,
        latency_ms=elapsed_ms,
        status_code=response.status_code,
        chunk_count=chunk_count,
    )


def run_webhook_case(
    client: httpx.Client,
    api_base: str,
    payload: dict,
    webhook_secret: str,
) -> RequestResult:
    """Execute one POST /webhook replay and measure request latency."""
    url = f"{api_base.rstrip('/')}/webhook"
    payload_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    signature = sign_webhook_payload(webhook_secret, payload_bytes)

    headers = {
        "Content-Type": "application/json",
        "X-GitHub-Event": "pull_request",
        "X-Hub-Signature-256": signature,
    }

    started = time.perf_counter()
    response = client.post(url, content=payload_bytes, headers=headers, timeout=30)
    elapsed_ms = (time.perf_counter() - started) * 1000.0

    return RequestResult(
        endpoint="/webhook",
        ok=response.status_code == 200,
        latency_ms=elapsed_ms,
        status_code=response.status_code,
    )


def run_dataset(
    api_base: str,
    dataset: dict,
    webhook_secret: str | None,
) -> tuple[dict, list[dict]]:
    """Run ingest and webhook dataset cases and return summary plus raw results."""
    request_results: list[RequestResult] = []

    with httpx.Client() as client:
        for ingest_case in dataset.get("ingest_files", []):
            request_results.append(run_ingest_case(client, api_base, ingest_case))

        webhook_payloads = dataset.get("webhook_payloads", [])
        if webhook_payloads and not webhook_secret:
            raise ValueError(
                "Dataset includes webhook_payloads but no --webhook-secret was provided."
            )

        for webhook_payload in webhook_payloads:
            request_results.append(
                run_webhook_case(client, api_base, webhook_payload, webhook_secret or "")
            )

        duplicate_response = client.get(
            f"{api_base.rstrip('/')}/dashboard/duplicate-clusters",
            params={"limit": 200},
            timeout=30,
        )

    duplicate_clusters: list[dict] = []
    if duplicate_response.status_code == 200:
        response_body = duplicate_response.json()
        if isinstance(response_body, dict):
            duplicate_clusters = list(response_body.get("clusters", []))

    summary = summarize_results(request_results)
    summary["duplicate_clusters"] = summarize_duplicate_clusters(duplicate_clusters)
    raw_results = [
        {
            "endpoint": result.endpoint,
            "ok": result.ok,
            "status_code": result.status_code,
            "latency_ms": round(result.latency_ms, 2),
            "chunk_count": result.chunk_count,
        }
        for result in request_results
    ]
    return summary, raw_results


def parse_args() -> argparse.Namespace:
    """Parse CLI args for baseline and golden dataset instrumentation."""
    parser = argparse.ArgumentParser(
        description=(
            "Run ReservoirAI pilot baseline instrumentation against /ingest/file "
            "and optional /webhook replay payloads."
        )
    )
    parser.add_argument(
        "--api-base",
        default="http://localhost:8000",
        help="Base URL for backend API (default: http://localhost:8000).",
    )
    parser.add_argument(
        "--dataset",
        required=True,
        help="Path to dataset JSON with ingest_files and optional webhook_payloads.",
    )
    parser.add_argument(
        "--webhook-secret",
        default=None,
        help="Webhook secret used to sign replay payloads.",
    )
    parser.add_argument(
        "--baseline-report",
        default=None,
        help="Optional existing baseline report JSON to compute delta metrics.",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Optional path to write report JSON. Prints to stdout when omitted.",
    )
    parser.add_argument(
        "--label",
        default="pilot-run",
        help="Label for this run in the report output.",
    )
    parser.add_argument(
        "--gate-config",
        default=None,
        help="Optional JSON file with acceptance thresholds for baseline deltas.",
    )
    parser.add_argument(
        "--fail-on-gate",
        action="store_true",
        help="Exit with status 1 when gate checks fail.",
    )
    return parser.parse_args()


def run_pilot(args: argparse.Namespace) -> int:
    """Run instrumentation workflow and print or persist resulting report. Returns exit code."""
    dataset = load_json(args.dataset)

    summary, raw_results = run_dataset(
        api_base=args.api_base,
        dataset=dataset,
        webhook_secret=args.webhook_secret,
    )

    report = {
        "label": args.label,
        "api_base": args.api_base,
        "dataset_path": args.dataset,
        "metrics": summary,
        "raw_results": raw_results,
    }

    gate_failed = False
    if args.baseline_report:
        baseline = load_json(args.baseline_report)
        baseline_metrics = baseline.get("metrics", {})
        baseline_delta = compare_to_baseline(summary, baseline_metrics)
        report["baseline_delta"] = baseline_delta

        if args.gate_config:
            gate_config = load_json(args.gate_config)
            gate_result = evaluate_delta_gate(baseline_delta, gate_config)
            report["gate"] = gate_result
            gate_failed = not gate_result["passed"]

    report_json = json.dumps(report, indent=2)
    if args.output:
        output_path = Path(args.output)
        output_path.write_text(report_json + "\n", encoding="utf-8")
        print(f"Wrote report to {output_path}")
    else:
        print(report_json)

    if args.fail_on_gate and gate_failed:
        print("Gate failed. See report.gate for details.")
        return 1

    return 0


def main() -> int:
    """Entry point when script is run directly."""
    return run_pilot(parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
