"""Generate pilot insight report markdown from template and report JSON(s)."""

from __future__ import annotations

import json
import re
from pathlib import Path


def load_json(path: str | Path) -> dict:
    """Load JSON file into a dictionary."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _get_metrics(report: dict) -> dict:
    """Return metrics dict from a pilot report, with empty fallbacks."""
    return report.get("metrics") or {}


def _get_latency(report: dict) -> dict:
    """Return latency_ms dict from report metrics."""
    return _get_metrics(report).get("latency_ms") or {}


def _get_duplicate_clusters(report: dict) -> dict:
    """Return duplicate_clusters dict from report metrics."""
    return _get_metrics(report).get("duplicate_clusters") or {}


def build_placeholder_dict(
    *,
    baseline_report: dict | None = None,
    golden_report: dict | None = None,
    baseline_report_path: str | None = None,
    golden_report_path: str | None = None,
) -> dict[str, str]:
    """Build a dict of placeholder name -> string value from report JSON(s)."""
    primary = golden_report if golden_report is not None else baseline_report
    metrics = _get_metrics(primary) if primary else {}
    latency = _get_latency(primary) if primary else {}
    dup = _get_duplicate_clusters(primary) if primary else {}

    failure_rate = metrics.get("failure_rate_percent")
    avg_latency = latency.get("avg")
    cluster_count = dup.get("cluster_count")
    cross_repo_pct = dup.get("cross_repo_cluster_percent")

    gate_passed = ""
    if golden_report and "gate" in golden_report:
        gate = golden_report["gate"]
        gate_passed = "yes" if gate.get("passed") else "no"

    def _str(v: object) -> str:
        if v is None or v == "":
            return "—"
        return str(v)

    return {
        "baseline_report_path": _str(baseline_report_path),
        "golden_report_path": _str(golden_report_path),
        "failure_rate_percent": _str(failure_rate),
        "avg_latency_ms": _str(avg_latency),
        "duplicate_cluster_count": _str(cluster_count),
        "cross_repo_cluster_percent": _str(cross_repo_pct),
        "gate_passed": gate_passed,
    }


def fill_template(template_content: str, placeholders: dict[str, str]) -> str:
    """Replace {{ placeholder_name }} in template with values. Unknown placeholders become empty."""
    result = template_content
    for key, value in placeholders.items():
        pattern = r"\{\{\s*" + re.escape(key) + r"\s*\}\}"
        result = re.sub(pattern, value, result)
    return result


def generate_report(
    template_path: str | Path,
    *,
    baseline_report: dict | None = None,
    golden_report: dict | None = None,
    baseline_report_path: str | None = None,
    golden_report_path: str | None = None,
) -> str:
    """
    Load template and report JSON(s), build placeholders, and return filled markdown.
    """
    template_content = Path(template_path).read_text(encoding="utf-8")
    placeholders = build_placeholder_dict(
        baseline_report=baseline_report,
        golden_report=golden_report,
        baseline_report_path=baseline_report_path,
        golden_report_path=golden_report_path,
    )
    return fill_template(template_content, placeholders)


def run_report(
    template_path: str | Path,
    *,
    baseline_report_path: str | Path | None = None,
    golden_report_path: str | Path | None = None,
    output_path: str | Path | None = None,
) -> str:
    """
    Load template and report JSON(s) from paths, generate filled markdown.
    If output_path is set, write to file; otherwise return the markdown string.
    """
    baseline_report = load_json(baseline_report_path) if baseline_report_path else None
    golden_report = load_json(golden_report_path) if golden_report_path else None

    baseline_path_str = str(baseline_report_path) if baseline_report_path else None
    golden_path_str = str(golden_report_path) if golden_report_path else None

    markdown = generate_report(
        template_path,
        baseline_report=baseline_report,
        golden_report=golden_report,
        baseline_report_path=baseline_path_str,
        golden_report_path=golden_path_str,
    )

    if output_path:
        Path(output_path).write_text(markdown, encoding="utf-8")

    return markdown
