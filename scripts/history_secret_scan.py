#!/usr/bin/env python3
"""Scan reachable Git history for secret-shaped content without printing secrets.

This is a local repository tool. It scans blobs reachable from local refs and,
optionally, local reflogs. It does not fetch remote pull-request refs, Actions
artifacts, release assets, or external mirrors; those remain separate evidence
lanes. Findings contain hashes and locations only.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from typing import Iterable

PATTERNS: tuple[tuple[str, re.Pattern[bytes]], ...] = (
    ("github_token", re.compile(rb"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("openai_api_key", re.compile(rb"\bsk-[A-Za-z0-9]{20,}\b")),
    ("anthropic_api_key", re.compile(rb"\bsk-ant-[A-Za-z0-9_-]{16,}\b")),
    ("slack_token", re.compile(rb"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("aws_access_key", re.compile(rb"\bAKIA[0-9A-Z]{16}\b")),
    ("private_key", re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("generic_bearer", re.compile(rb"(?i)\bBearer\s+[A-Za-z0-9._-]{24,}")),
    ("generic_secret_assignment", re.compile(rb"(?i)\b(?:api[_-]?key|token|secret)\b\s*[:=]\s*['\"][^'\"\r\n]{12,}['\"]")),
)

ALLOWED_MARKERS = tuple(marker.lower() for marker in (
    b"<token>", b"<api-key>", b"<api_key>", b"<secret>", b"example",
    b"placeholder", b"redacted", b"masked", b"dummy", b"fake", b"test",
    b"your-token-here", b"replace-me", b"${{ secrets.",
))
KNOWN_SYNTHETIC_MATCH_SHA256 = {
    # Hash-bound historical test/documentation fixtures. Raw values are not
    # retained here or in reports.
    "26c58bfde0c4ce6861aa5968ff78d6c1a86b7e06671af70210f5718e29c6a7d3",
    "ac1035bee46421e23d86d0d623af58c1566688fa64d9018dc62b2b85f97ffc56",
    "f8e8bdb7d068a65e58f13075f7ed326cf16311d213c8b03749e6717514c354e1",
}


@dataclass(frozen=True)
class Finding:
    blob_sha: str
    path_hint: str
    kind: str
    line: int
    match_sha256: str
    source: str


class ScanError(RuntimeError):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def git(
    root: Path,
    args: list[str],
    input_bytes: bytes | None = None,
    *,
    timeout_seconds: float = 15.0,
) -> bytes:
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            input=input_bytes,
            check=False,
            capture_output=True,
            timeout=timeout_seconds,
        )
    except subprocess.TimeoutExpired as exc:
        raise ScanError(f"git {' '.join(args)} exceeded {timeout_seconds:g}s") from exc
    if result.returncode != 0:
        raise ScanError((result.stderr or result.stdout).decode("utf-8", errors="replace").strip())
    return result.stdout


def require_root(root: Path) -> Path:
    resolved = root.expanduser().resolve()
    top = Path(git(resolved, ["rev-parse", "--show-toplevel"]).decode().strip()).resolve()
    if top != resolved:
        raise ScanError(f"expected repo root {resolved}, got {top}")
    return resolved


def object_paths(root: Path, include_reflog: bool) -> dict[str, set[str]]:
    commands = [["rev-list", "--objects", "--all"]]
    if include_reflog:
        commands.append(["rev-list", "--objects", "--reflog", "--all"])
    mapping: dict[str, set[str]] = {}
    for command in commands:
        for raw in git(root, command).decode("utf-8", errors="replace").splitlines():
            if not raw:
                continue
            sha, _, path = raw.partition(" ")
            mapping.setdefault(sha, set()).add(path or "<unknown>")
    return mapping


def batch_check(root: Path, shas: Iterable[str]) -> dict[str, tuple[str, int]]:
    payload = ("\n".join(shas) + "\n").encode()
    output = git(root, ["cat-file", "--batch-check=%(objectname) %(objecttype) %(objectsize)"], payload)
    result: dict[str, tuple[str, int]] = {}
    for line in output.decode().splitlines():
        parts = line.split()
        if len(parts) == 3:
            result[parts[0]] = (parts[1], int(parts[2]))
    return result


def blob(root: Path, sha: str) -> bytes:
    return git(root, ["cat-file", "blob", sha])


def binary(data: bytes) -> bool:
    return b"\x00" in data[:8192]


def ignored(line: bytes, match: bytes) -> bool:
    del line
    return hashlib.sha256(match).hexdigest() in KNOWN_SYNTHETIC_MATCH_SHA256


def scan(
    root: Path,
    *,
    include_reflog: bool = False,
    max_blob_bytes: int = 5 * 1024 * 1024,
    max_objects: int = 100_000,
    max_findings: int = 1_000,
    timeout_seconds: float = 60.0,
) -> dict[str, object]:
    root = require_root(root)
    if max_objects < 1 or max_findings < 1 or timeout_seconds <= 0:
        raise ScanError("max_objects, max_findings, and timeout_seconds must be positive")
    deadline = time.monotonic() + timeout_seconds
    paths = object_paths(root, include_reflog)
    if len(paths) > max_objects:
        raise ScanError(f"object limit exceeded: {len(paths)} > {max_objects}")
    metadata = batch_check(root, paths)
    findings: list[Finding] = []
    ignored_known_synthetic = 0
    skipped_large = 0
    skipped_binary = 0
    scanned = 0
    for sha, path_hints in paths.items():
        if time.monotonic() > deadline:
            raise ScanError(f"scan deadline exceeded: {timeout_seconds:g}s")
        kind_size = metadata.get(sha)
        if not kind_size or kind_size[0] != "blob":
            continue
        size = kind_size[1]
        if size > max_blob_bytes:
            skipped_large += 1
            continue
        data = blob(root, sha)
        if binary(data):
            skipped_binary += 1
            continue
        scanned += 1
        for line_no, line in enumerate(data.splitlines(), start=1):
            for kind, pattern in PATTERNS:
                for match in pattern.finditer(line):
                    raw = match.group(0)
                    digest = hashlib.sha256(raw).hexdigest()
                    if ignored(line, raw):
                        ignored_known_synthetic += 1
                        continue
                    for hint in sorted(path_hints):
                        findings.append(Finding(sha, hint, kind, line_no, digest, "reachable_git_blob"))
                        if len(findings) >= max_findings:
                            raise ScanError(f"finding limit reached: {max_findings}")
    return {
        "schema": "forgekeeper-git-history-secret-scan/v1",
        "captured_at_utc": utc_now(),
        "repo_root": str(root),
        "head": git(root, ["rev-parse", "HEAD"]).decode().strip(),
        "include_reflog": include_reflog,
        "max_blob_bytes": max_blob_bytes,
        "max_objects": max_objects,
        "max_findings": max_findings,
        "timeout_seconds": timeout_seconds,
        "scanned_text_blobs": scanned,
        "skipped_large_blobs": skipped_large,
        "skipped_binary_blobs": skipped_binary,
        "finding_count": len(findings),
        "ignored_known_synthetic_matches": ignored_known_synthetic,
        "findings": [asdict(item) for item in findings],
        "raw_secret_values_in_report": False,
        "coverage_limits": [
            "remote PR refs not fetched by this script",
            "GitHub Actions logs and artifacts not scanned",
            "release assets not scanned",
            "external mirrors and index caches not scanned",
        ],
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--json-out", required=True, type=Path)
    parser.add_argument("--include-reflog", action="store_true")
    parser.add_argument("--max-blob-mib", type=float, default=5.0)
    parser.add_argument("--max-objects", type=int, default=100_000)
    parser.add_argument("--max-findings", type=int, default=1_000)
    parser.add_argument("--timeout-seconds", type=float, default=60.0)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    try:
        payload = scan(
            args.repo,
            include_reflog=args.include_reflog,
            max_blob_bytes=int(args.max_blob_mib * 1024 * 1024),
            max_objects=args.max_objects,
            max_findings=args.max_findings,
            timeout_seconds=args.timeout_seconds,
        )
    except (ScanError, OSError, ValueError) as exc:
        print(f"scan failed: {exc}", file=sys.stderr)
        return 3
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: payload[key] for key in ("head", "scanned_text_blobs", "finding_count")}, indent=2))
    return 2 if payload["finding_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
