"""Scan tool logs and v2-dev git blobs for secret-like patterns.

Writes filenames and pattern TYPE names only. Never writes match text.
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
    ("long_hex_token_40plus", re.compile(rb"\b[a-fA-F0-9]{40,}\b")),
    ("long_base64_token_40plus", re.compile(rb"(?<![A-Za-z0-9+/])[A-Za-z0-9+/]{40,}={0,2}(?![A-Za-z0-9+/=])")),
]


def scan_bytes(data: bytes) -> list[str]:
    return [name for name, rx in PATTERNS if rx.search(data)]


def scan_logs() -> tuple[int, list[tuple[str, list[str]]]]:
    if not LOG_DIR.exists():
        return 0, []
    files = sorted(LOG_DIR.glob("*"))
    hits = []
    for path in files:
        if not path.is_file():
            continue
        types = scan_bytes(path.read_bytes())
        if types:
            hits.append((path.name, types))
    return len(list(LOG_DIR.glob("*"))), hits


def git(*args: str) -> str:
    r = subprocess.run(
        ["git", *args],
        cwd=REPO,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if r.returncode != 0:
        return f"EXIT {r.returncode}\n{r.stderr}"
    return r.stdout


def scan_git_tree() -> tuple[str, list[tuple[str, list[str]]]]:
    listing = git("ls-tree", "-r", "--name-only", "v2-dev")
    paths = [p for p in listing.splitlines() if p]
    hits = []
    for rel in paths:
        blob = subprocess.run(
            ["git", "show", f"v2-dev:{rel}"],
            cwd=REPO,
            capture_output=True,
        )
        if blob.returncode != 0:
            continue
        types = scan_bytes(blob.stdout)
        if types:
            hits.append((rel, types))
    return f"git ls-tree -r --name-only v2-dev; git show v2-dev:<path> (n={len(paths)})", hits


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    n_files, log_hits = scan_logs()
    cmd, git_hits = scan_git_tree()
    lines = [
        "Axiom secrets scan — pattern TYPES and file names only. No match values.",
        "Patterns: gsk_prefix, tvly_prefix, connection_string_with_password, long_hex_token_40plus, long_base64_token_40plus",
        "",
        "=== backend/tools/logs (working tree, including untracked) ===",
        f"files_on_disk: {n_files}",
        f"files_with_hits: {len(log_hits)}",
    ]
    if not log_hits:
        lines.append("hits: none")
    else:
        for name, types in log_hits:
            lines.append(f"{name}: {', '.join(types)}")
    lines += [
        "",
        "=== git history / tree of v2-dev (current tree blobs) ===",
        f"command: {cmd}",
        f"blobs_with_hits: {len(git_hits)}",
        "note: long_hex_token_40plus often matches git SHAs and content hashes; long_base64_token_40plus has false positives.",
    ]
    if not git_hits:
        lines.append("hits: none")
    else:
        for name, types in git_hits:
            lines.append(f"{name}: {', '.join(types)}")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {OUT} (log_hits={len(log_hits)} git_hits={len(git_hits)} files_on_disk={n_files})")


if __name__ == "__main__":
    main()
