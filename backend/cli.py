"""Reservoir CLI: reservoir scan and related commands."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

import httpx

SEP = "━━━━━━━━━━━━━━━━━━━━━━━━"
TOP_CAPABILITIES = 10
TOP_CLUSTERS = 10
AI_SIGNAL_EXAMPLES = 2


def _capability_label_for_cluster(cluster: dict) -> str:
    """Derive a capability label from cluster locations (most common name or first path)."""
    locations = cluster.get("locations") or []
    if not locations:
        return "Unknown"
    names = [loc.get("name") for loc in locations if loc.get("name")]
    if names:
        most_common = Counter(names).most_common(1)[0][0]
        return most_common or "Unknown"
    path = locations[0].get("path")
    return path or "Unknown"


def _repos_from_cluster(cluster: dict) -> list[str]:
    """Unique repo names from cluster locations."""
    locations = cluster.get("locations") or []
    return sorted({loc.get("repo") for loc in locations if loc.get("repo")})


def _print_report(
    org: dict,
    clusters: list[dict],
    capabilities: list[dict],
) -> None:
    """Print the organization capability report to stdout."""
    repos = org.get("repos_indexed", 0)
    files = org.get("files_analyzed", 0)
    functions = org.get("functions_detected", 0)
    dup_pct = org.get("duplication_percent", 0)

    print(f"Scanning {repos} repositories...")
    print()
    print(f"Repositories analyzed: {repos}")
    print(f"Total files analyzed: {files}")
    print(f"Total functions detected: {functions}")
    print()
    print(SEP)
    print("ORGANIZATION CAPABILITY REPORT")
    print(SEP)
    print()
    print("Top Reused Capabilities")
    print()
    for i, cap in enumerate(capabilities[:TOP_CAPABILITIES], 1):
        name = cap.get("capability", "—")
        repo_count = cap.get("repo_count", 0)
        usage = cap.get("usage_count", 0)
        print(f"{i}. {name}")
        print(f"   Found in: {repo_count} repos")
        print(f"   Implementations: {usage}")
        print()
    if not capabilities:
        print("(none)")
        print()

    print(SEP)
    print("DUPLICATE CLUSTERS")
    print(SEP)
    print()
    if not clusters:
        print("No duplicate clusters detected.")
        print()
    else:
        for i, cluster in enumerate(clusters[:TOP_CLUSTERS], 1):
            label = _capability_label_for_cluster(cluster)
            repos_list = _repos_from_cluster(cluster)
            print(f"Cluster #{i}")
            print(f"Capability: {label}")
            print("Similarity: 100%")
            print()
            print("Repos:")
            for r in repos_list:
                print(f"- {r}")
            print()

    print(SEP)
    print("AI GENERATION SIGNALS")
    print(SEP)
    print()
    cross_repo = [c for c in clusters if (c.get("repo_count") or 0) >= 2]
    n_ai = len(cross_repo)
    print(f"Possible AI-generated duplication: {n_ai} clusters")
    print()
    print("Examples:")
    if not cross_repo:
        print("(none detected)")
    else:
        for cluster in cross_repo[:AI_SIGNAL_EXAMPLES]:
            label = _capability_label_for_cluster(cluster)
            repo_count = cluster.get("repo_count", 0)
            print(f"- {label} recreated in {repo_count} repos")
    print()

    print(SEP)
    print("ORG DUPLICATION RATE")
    print(SEP)
    print()
    print(f"Estimated duplicate capability rate: {dup_pct}%")
    multi_repo_caps = sum(1 for c in capabilities if (c.get("repo_count") or 0) > 1)
    print(f"Potential reusable capabilities: {multi_repo_caps}")
    print()


def cmd_scan(api_base: str, limit_clusters: int, limit_capabilities: int) -> int:
    """Fetch dashboard data and print the capability report. Returns exit code."""
    base = api_base.rstrip("/")
    try:
        with httpx.Client(timeout=30.0) as client:
            overview_resp = client.get(f"{base}/dashboard/org-overview")
            overview_resp.raise_for_status()
            org = overview_resp.json()

            clusters_resp = client.get(
                f"{base}/dashboard/duplicate-clusters",
                params={"limit": limit_clusters},
            )
            clusters_resp.raise_for_status()
            clusters_data = clusters_resp.json()
            clusters = clusters_data.get("clusters", [])

            cap_resp = client.get(
                f"{base}/dashboard/capability-summary",
                params={"limit": limit_capabilities},
            )
            cap_resp.raise_for_status()
            cap_data = cap_resp.json()
            capabilities = cap_data.get("capabilities", [])
    except httpx.ConnectError as e:
        print(f"Error: Could not connect to API at {api_base}", file=sys.stderr)
        print(f"  {e}", file=sys.stderr)
        return 1
    except httpx.HTTPStatusError as e:
        print(f"Error: API returned {e.response.status_code}", file=sys.stderr)
        print(f"  {e.response.text[:500]}", file=sys.stderr)
        return 1

    _print_report(org, clusters, capabilities)
    return 0


def parse_args() -> argparse.Namespace:
    """Parse reservoir CLI arguments."""
    parser = argparse.ArgumentParser(
        prog="reservoir",
        description="Reservoir CLI for organization capability reports.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan_parser = subparsers.add_parser("scan", help="Print organization capability report from running API.")
    scan_parser.add_argument(
        "--api-base",
        default="http://localhost:8000",
        help="Base URL for backend API (default: http://localhost:8000).",
    )
    scan_parser.add_argument(
        "--limit-clusters",
        type=int,
        default=100,
        metavar="N",
        help="Max duplicate clusters to fetch (default: 100).",
    )
    scan_parser.add_argument(
        "--limit-capabilities",
        type=int,
        default=200,
        metavar="N",
        help="Max capabilities to fetch (default: 200).",
    )

    pilot_parser = subparsers.add_parser(
        "pilot",
        help="Run baseline/golden dataset instrumentation against the API.",
    )
    pilot_parser.add_argument(
        "--dataset",
        required=True,
        help="Path to dataset JSON with ingest_files and optional webhook_payloads.",
    )
    pilot_parser.add_argument(
        "--api-base",
        default="http://localhost:8000",
        help="Base URL for backend API (default: http://localhost:8000).",
    )
    pilot_parser.add_argument(
        "--webhook-secret",
        default=None,
        help="Webhook secret used to sign replay payloads.",
    )
    pilot_parser.add_argument(
        "--baseline-report",
        default=None,
        help="Optional existing baseline report JSON to compute delta metrics.",
    )
    pilot_parser.add_argument(
        "--output",
        default=None,
        help="Optional path to write report JSON. Prints to stdout when omitted.",
    )
    pilot_parser.add_argument(
        "--label",
        default="pilot-run",
        help="Label for this run in the report output.",
    )
    pilot_parser.add_argument(
        "--gate-config",
        default=None,
        help="Optional JSON file with acceptance thresholds for baseline deltas.",
    )
    pilot_parser.add_argument(
        "--fail-on-gate",
        action="store_true",
        help="Exit with status 1 when gate checks fail.",
    )

    report_parser = subparsers.add_parser(
        "report",
        help="Generate pilot insight report markdown from baseline/golden report JSON.",
    )
    report_parser.add_argument(
        "--baseline-report",
        default=None,
        help="Path to baseline report JSON.",
    )
    report_parser.add_argument(
        "--golden-report",
        default=None,
        help="Path to golden report JSON (optional if only baseline is used).",
    )
    default_template = BACKEND_ROOT.parent / "docs" / "pilot" / "insight-report.template.md"
    report_parser.add_argument(
        "--template",
        default=str(default_template),
        help=f"Path to insight report template (default: {default_template}).",
    )
    report_parser.add_argument(
        "--output",
        default=None,
        help="Path to write report markdown. Print to stdout when omitted.",
    )

    return parser.parse_args()


def cmd_pilot(args: argparse.Namespace) -> int:
    """Run pilot baseline/golden instrumentation. Returns exit code."""
    repo_root = BACKEND_ROOT.parent
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    from backend.scripts.pilot_baseline_runner import run_pilot

    pilot_args = argparse.Namespace(
        dataset=args.dataset,
        api_base=args.api_base,
        webhook_secret=args.webhook_secret,
        baseline_report=args.baseline_report,
        output=args.output,
        label=args.label,
        gate_config=args.gate_config,
        fail_on_gate=args.fail_on_gate,
    )
    return run_pilot(pilot_args)


def cmd_report(args: argparse.Namespace) -> int:
    """Generate insight report markdown. Returns exit code."""
    from app.insight_report import run_report

    if not args.baseline_report and not args.golden_report:
        print("Error: Provide at least one of --baseline-report or --golden-report.", file=sys.stderr)
        return 1

    try:
        markdown = run_report(
            args.template,
            baseline_report_path=args.baseline_report,
            golden_report_path=args.golden_report,
            output_path=args.output,
        )
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in report file: {e}", file=sys.stderr)
        return 1

    if not args.output:
        print(markdown)
    else:
        print(f"Wrote report to {args.output}")
    return 0


def main() -> int:
    """Entry point for reservoir CLI."""
    args = parse_args()
    if args.command == "scan":
        return cmd_scan(
            api_base=args.api_base,
            limit_clusters=args.limit_clusters,
            limit_capabilities=args.limit_capabilities,
        )
    if args.command == "pilot":
        return cmd_pilot(args)
    if args.command == "report":
        return cmd_report(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
