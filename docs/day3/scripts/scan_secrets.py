"""Scan tool logs and full v2-dev git history for secret-like patterns.

Writes ONLY file name, line number, and pattern type. Never writes match values.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
LOG_DIR = REPO / "backend" / "tools" / "logs"
OUT = REPO / "docs" / "day3" / "evidence" / "secrets_scan_tool_logs.txt"

PATTERNS = [
    ("gsk_prefix", re.compile(rb"gsk_")),
    ("tvly_prefix", re.compile(rb"tvly-")),
    (
        "connection_string_with_password",
        re.compile(
            rb"(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|rediss)://[^\s:]+:[^\s@]+@",
            re.I,
        ),
    ),
    ("api_key", re.compile(rb"api_key", re.I)),
    ("authorization_bearer", re.compile(rb"Authorization:\s*Bearer", re.I)),
    ("long_hex_token_40plus", re.compile(rb"\b[a-fA-F0-9]{40,}\b")),
    ("long_base64_token_40plus", re.compile(rb"(?<![A-Za-z0-9+/])[A-Za-z0-9+/]{40,}={0,2}(?![A-Za-z0-9+/=])")),
]


def scan_lines(data: bytes) -> list[tuple[int, str]]:
    hits: list[tuple[int, str]] = []
    for lineno, line in enumerate(data.splitlines(), start=1):
        for name, rx in PATTERNS:
            if rx.search(line):
                hits.append((lineno, name))
    return hits


def scan_logs() -> tuple[int, list[tuple[str, int, str]]]:
    if not LOG_DIR.exists():
        return 0, []
    files = sorted(p for p in LOG_DIR.glob("*") if p.is_file())
    hits: list[tuple[str, int, str]] = []
    for path in files:
        for lineno, ptype in scan_lines(path.read_bytes()):
            hits.append((path.name, lineno, ptype))
    return len(files), hits


def scan_git_history() -> tuple[int, list[tuple[str, int, str]]]:
    rev = subprocess.run(
        ["git", "rev-list", "--objects", "v2-dev"],
        cwd=REPO,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    blobs: list[tuple[str, str]] = []
    seen_shas: set[str] = set()
    for line in rev.stdout.splitlines():
        parts = line.split(" ", 1)
        if len(parts) == 2:
            sha, path = parts
            if sha not in seen_shas:
                seen_shas.add(sha)
                blobs.append((sha, path))

    proc = subprocess.Popen(
        ["git", "cat-file", "--batch"],
        cwd=REPO,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    )
    assert proc.stdin is not None and proc.stdout is not None
    # Filter to blobs only using --batch-check first
    chk = subprocess.run(
        ["git", "cat-file", "--batch-check"],
        cwd=REPO,
        input="\n".join(sha for sha, _ in blobs) + "\n",
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    blob_entries: list[tuple[str, str]] = []
    for (sha, path), info in zip(blobs, chk.stdout.splitlines()):
        parts = info.split()
        if len(parts) >= 2 and parts[1] == "blob":
            blob_entries.append((sha, path))
    proc.terminate()

    hits: list[tuple[str, int, str]] = []
    for sha, path in blob_entries:
        res = subprocess.run(
            ["git", "cat-file", "blob", sha],
            cwd=REPO,
            capture_output=True,
        )
        if res.returncode != 0:
            continue
        for lineno, ptype in scan_lines(res.stdout):
            hits.append((f"{path}@{sha[:7]}", lineno, ptype))
    return len(blob_entries), hits


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    n_files, log_hits = scan_logs()
    n_blobs, git_hits = scan_git_history()
    lines = [
        "Axiom secrets scan — ONLY file name, line number, and pattern type. NEVER match values.",
        "Commands:",
        "  1) C:\\Users\\aryan\\anaconda3\\python.exe docs\\day3\\scripts\\scan_secrets.py",
        "  2) git rev-list --objects v2-dev | git cat-file --batch-check (blobs scanned via git cat-file blob)",
        "Patterns: gsk_prefix, tvly_prefix, connection_string_with_password, api_key, authorization_bearer, long_hex_token_40plus, long_base64_token_40plus",
        "",
        "=== backend/tools/logs (on disk) ===",
        f"files_scanned: {n_files}",
        f"total_hits: {len(log_hits)}",
    ]
    if not log_hits:
        lines.append("hits: none")
    else:
        for fname, lineno, ptype in log_hits:
            lines.append(f"{fname}:{lineno}: {ptype}")

    lines += [
        "",
        "=== full git history of v2-dev ===",
        f"unique_blobs_scanned: {n_blobs}",
        f"total_hits: {len(git_hits)}",
    ]
    if not git_hits:
        lines.append("hits: none")
    else:
        for bname, lineno, ptype in git_hits:
            lines.append(f"{bname}:{lineno}: {ptype}")

    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {OUT} (files={n_files} log_hits={len(log_hits)} blobs={n_blobs} git_hits={len(git_hits)})")


if __name__ == "__main__":
    main()
