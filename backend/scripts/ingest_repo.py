"""Upload a full local repo into Reservoir via POST /ingest/repo (one request)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import httpx

# Extensions to ingest (source and config; skip binaries and huge dirs)
INGEST_EXTENSIONS = {".ts", ".html", ".scss", ".css", ".js", ".json"}
SKIP_DIRS = {"node_modules", ".git", "dist", ".angular", "android", "ios", "coverage", ".vscode"}


def collect_files(repo_root: Path) -> list[Path]:
    """Return repo-relative paths of files to ingest."""
    out: list[Path] = []
    repo_root = repo_root.resolve()
    for p in repo_root.rglob("*"):
        if not p.is_file():
            continue
        if any(part in p.parts for part in SKIP_DIRS):
            continue
        if p.suffix.lower() not in INGEST_EXTENSIONS:
            continue
        try:
            rel = p.relative_to(repo_root)
        except ValueError:
            continue
        out.append(rel)
    return sorted(out)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Upload a full repo into Reservoir via POST /ingest/repo (one request)."
    )
    parser.add_argument(
        "--repo",
        default="budgetApp",
        help="Repo name for ingest (default: budgetApp).",
    )
    parser.add_argument(
        "--repo-dir",
        required=True,
        help="Path to the repo root (e.g. path to budgetApp folder).",
    )
    parser.add_argument(
        "--api-base",
        default="http://localhost:8000",
        help="Base URL for Reservoir API (default: http://localhost:8000).",
    )
    parser.add_argument(
        "--commit-sha",
        default="ingest",
        help="Commit ref to store (default: ingest).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only list files that would be ingested, do not POST.",
    )
    parser.add_argument(
        "--output-payload",
        metavar="FILE",
        help="Write JSON payload to file instead of POSTing (for use in Swagger/curl).",
    )
    args = parser.parse_args()

    repo_root = Path(args.repo_dir).resolve()
    if not repo_root.is_dir():
        print(f"Error: not a directory: {repo_root}", file=sys.stderr)
        return 1

    file_paths = collect_files(repo_root)
    if not file_paths:
        print("No files to ingest (check --repo-dir and skipped dirs).", file=sys.stderr)
        return 1

    print(f"Found {len(file_paths)} files under {repo_root}")
    if args.dry_run:
        for f in file_paths:
            print(f"  {f}")
        return 0

    files_payload: list[dict] = []
    for rel in file_paths:
        path_str = str(rel).replace("\\", "/")
        full = repo_root / rel
        try:
            content = full.read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            print(f"  SKIP {path_str}: read error {e}", file=sys.stderr)
            continue
        files_payload.append({"path": path_str, "content": content})

    if not files_payload:
        print("No file contents read.", file=sys.stderr)
        return 1

    body = {
        "repo": args.repo,
        "commit_sha": args.commit_sha,
        "files": files_payload,
    }

    if args.output_payload:
        import json
        out_path = Path(args.output_payload)
        out_path.write_text(json.dumps(body, indent=2), encoding="utf-8")
        print(f"Wrote payload ({len(files_payload)} files) to {out_path}")
        return 0

    url = f"{args.api_base.rstrip('/')}/ingest/repo"
    try:
        with httpx.Client() as client:
            r = client.post(url, json=body, timeout=120)
    except Exception as e:
        print(f"Request failed: {e}", file=sys.stderr)
        return 1

    if r.status_code != 200:
        print(f"HTTP {r.status_code}: {r.text[:500]}", file=sys.stderr)
        return 1

    data = r.json()
    ingested = data.get("ingested", 0)
    failed = data.get("failed", 0)
    results = data.get("results", [])

    for res in results:
        path_str = res.get("path", "?")
        if res.get("ok"):
            n = len(res.get("chunk_ids", []))
            print(f"  OK   {path_str} -> {n} chunks")
        else:
            print(f"  FAIL {path_str} -> {res.get('error', 'unknown')}")

    print(f"\nDone: {ingested} ingested, {failed} failed.")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
