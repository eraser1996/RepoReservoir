"""Collect repo-relative file paths for ingest. Excludes package/dependency locations."""

from __future__ import annotations

from pathlib import Path

# Extensions to ingest (parser-supported code and common config). Align with docs/repo-upload-and-chunking.md.
INGEST_EXTENSIONS = {
    ".py",
    ".js", ".mjs", ".cjs",
    ".ts", ".mts", ".cts",
    ".html", ".scss", ".css", ".json",
    ".go", ".java", ".cs", ".rs", ".rb", ".php",
}

# Package and dependency locations: never ingest vendored or installed code.
# Any path segment matching one of these is skipped during collection.
SKIP_DIRS = frozenset({
    "node_modules",
    "vendor",
    "__pycache__",
    "venv",
    ".venv",
    "env",
    "bower_components",
    "jspm_packages",
    ".angular",
    "dist",
    "android",
    "ios",
    "coverage",
    ".vscode",
    ".git",
    ".gradle",
    ".m2",
    ".npm",
    ".yarn",
})


def collect_files(repo_root: Path) -> list[Path]:
    """Return repo-relative paths of files to ingest. Skips package locs and non-code extensions."""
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
