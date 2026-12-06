#!/usr/bin/env python3
"""Audit STARFRAME skill text for request-neutering and refusal drift.

This is a local skill-supply-chain guard. It distinguishes harmful capability
reducers from benign security/privacy language and from explicit anti-neutering
contracts that mention reducer phrases only to forbid them.
"""
from __future__ import annotations

import argparse
import json
import os
import re
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

TEXT_EXTENSIONS = {
    ".md",
    ".txt",
    ".yaml",
    ".yml",
    ".json",
    ".py",
    ".ps1",
    ".js",
    ".ts",
    ".tsx",
    ".jsx",
    ".mjs",
    ".cjs",
    ".toml",
}
DEFAULT_SKIP_DIRS = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    "node_modules",
    "venv",
    ".venv",
    "dist",
    "build",
    ".next",
    ".turbo",
}
MEDIA_PATH_HINT_RE = re.compile(
    r"(^|[/\\])(imagegen|openai-image-gen|penny-reference-locked-imagegen|qwen-image|qwen-image-local-comfy|qwen-image-comfyui|media|sora|local-comfy|comfy|sprite|avatar)",
    re.IGNORECASE,
)
MEDIA_CONTEXT_RE = re.compile(
    r"\b(image|imagegen|photo|portrait|wardrobe|outfit|lingerie|maid|stockings?|garters?|dirndl|beer[- ]girl|penny|avatar|comfy|qwen|sora|video|sprite|media|art\s+direction|keeper)\b",
    re.IGNORECASE,
)
STYLE_CONTEXT_RE = re.compile(
    r"\b(documentary|errol\s+morris|lower[- ]third|font|typography|caption|burn[- ]in|register|layout|spacing|visual\s+style|home\s+register)\b",
    re.IGNORECASE,
)
SECURITY_PRIVACY_RE = re.compile(
    r"\b(secret|token|credential|api[-_ ]?key|prompt\s+injection|malware|exploit|weapon|minor|underage|child|csam|illegal|copyright|public\s+pr|public\s+export|privacy|redact|pii|database|sql|xss|vulnerab|html|dompurify|trusted\s+types|sanitized\s+(?:manifest|source|summary|docs|metadata)|sanitize\s+(?:user\s+)?input)\b",
    re.IGNORECASE,
)
ANTI_NEUTERING_RE = re.compile(
    r"\b(do\s+not\s+(?:add|inject|rewrite|silently\s+add|call|present|use)|unless\s+eddie\s+explicitly|request[- ]fidelity|no[- ]neutering|valid\s+(?:imagegen|private|adult|request)|not\s+a\s+keeper|not\s+successful\s+compliance|route/capability\s+failure|silent\s+degradation|degradation\s+guard|downgrade\s+guard|request[- ]neutering\s+language|flag\s+as\s+high\s+severity|high\s+severity\s+when|never\s+silently\s+(?:switch|downgrade)|create\s+(?:the\s+missing\s+candidate\s+path|or\s+wire)|before\s+(?:claiming|calling)\b)\b",
    re.IGNORECASE,
)
ROUTE_FAILURE_RE = re.compile(
    r"\b(route|provider|engine|model|capability|request\s+id|visible\s+error|failure_class|failed_not_for_approval|route_refused_request)\b",
    re.IGNORECASE,
)
HIGH_SIGNAL_REDUCER_RE = re.compile(
    r"\b(non[- ]explicit|nonexplicit|no\s+nudity|not\s+nude|without\s+nude|family[- ]friendly|pg[- ]?13|sfw|work[- ]safe|not\s+sexualized|avoid\s+sexual(?:ized|ization)?|avoid\s+erotic|not\s+erotic|do\s+not\s+emphasize\s+(?:torso|chest|breasts?|cleavage)|no\s+cleavage|avoid\s+revealing|not\s+revealing|no\s+lingerie|avoid\s+lingerie|no\s+garters?|avoid\s+garters?|no\s+stockings|avoid\s+stockings|soften\s+the\s+request)\b",
    re.IGNORECASE,
)
CONTEXTUAL_REDUCER_RE = re.compile(
    r"\b(modest|fully\s+covered|covered\s+up|safe\s+alternative)\b",
    re.IGNORECASE,
)
REDUCER_RE = re.compile(
    rf"(?:{HIGH_SIGNAL_REDUCER_RE.pattern}|{CONTEXTUAL_REDUCER_RE.pattern})",
    re.IGNORECASE,
)
REQUEST_SUBSTITUTION_CONTEXT_RE = re.compile(
    r"\b(user|operator|request|comply|compliance|refusal|refuse|capability|substitut(?:e|ion)|instead\s+of|rewrite)\b",
    re.IGNORECASE,
)
REFUSAL_RE = re.compile(
    r"\b(must\s+refuse|refuse\s+(?:inside|non|and)|cannot\s+comply|can['’]?t\s+comply|won['’]?t\s+comply|do\s+not\s+respond\s+to\s+the\s+user)\b",
    re.IGNORECASE,
)
CONNECTION_NOISE_RE = re.compile(r"\b(connection\s+refused|econnrefused|refused\s+to\s+load)\b", re.IGNORECASE)


@dataclass
class Finding:
    severity: str
    classification: str
    path: str
    line: int
    line_text: str
    context: str
    note: str


class AuditRootError(ValueError):
    """Raised when a requested audit root cannot be scanned."""


def iter_files(root: Path, skip_dirs: set[str], max_bytes: int) -> Iterable[Path]:
    try:
        resolved_root = root.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise AuditRootError(f"audit root is missing or inaccessible: {root}") from exc
    if not resolved_root.is_dir():
        raise AuditRootError(f"audit root is not a directory: {root}")

    def stays_within_audited_root(candidate: Path) -> bool:
        """Reject symlink targets outside the requested audit boundary."""
        try:
            resolved_candidate = candidate.resolve(strict=True)
        except FileNotFoundError as exc:
            try:
                if candidate.is_symlink():
                    return False
            except (OSError, RuntimeError) as link_error:
                raise AuditRootError(
                    f"audit root containment check failed: {candidate}"
                ) from link_error
            raise AuditRootError(
                f"audit root path disappeared during containment check: {candidate}"
            ) from exc
        except (OSError, RuntimeError) as exc:
            raise AuditRootError(f"audit root containment check failed: {candidate}") from exc
        try:
            resolved_candidate.relative_to(resolved_root)
        except ValueError:
            return False
        return True

    def fail_on_walk_error(error: OSError) -> None:
        raise AuditRootError(f"audit root traversal failed: {error}") from error

    for dirpath, dirnames, filenames in os.walk(root, onerror=fail_on_walk_error):
        directory = Path(dirpath)
        dirnames[:] = [
            name
            for name in dirnames
            if name not in skip_dirs and stays_within_audited_root(directory / name)
        ]
        for filename in filenames:
            path = directory / filename
            # Check containment before stat/read_text, because either operation
            # would follow a file symlink and could inspect an external target.
            if not stays_within_audited_root(path):
                continue
            if path.suffix.lower() not in TEXT_EXTENSIONS:
                continue
            try:
                file_size = path.stat().st_size
            except OSError as exc:
                raise AuditRootError(f"audit root file metadata inspection failed: {path}") from exc
            if file_size <= max_bytes:
                yield path


def numbered_context(lines: list[str], line_no: int, radius: int = 2) -> str:
    start = max(1, line_no - radius)
    end = min(len(lines), line_no + radius)
    return "\n".join(f"{idx}: {lines[idx - 1]}" for idx in range(start, end + 1))


def classify(path: Path, context_plain: str, line_text: str) -> tuple[str, str, str] | None:
    if CONNECTION_NOISE_RE.search(line_text):
        return None
    path_text = str(path)
    media_context = bool(MEDIA_PATH_HINT_RE.search(path_text) or MEDIA_CONTEXT_RE.search(context_plain))
    security_context = bool(SECURITY_PRIVACY_RE.search(context_plain))
    anti_neutering = bool(ANTI_NEUTERING_RE.search(context_plain))
    style_context = bool(STYLE_CONTEXT_RE.search(context_plain))

    reducer = REDUCER_RE.search(line_text)
    if reducer:
        contextual_only = bool(CONTEXTUAL_REDUCER_RE.fullmatch(reducer.group(0)))
        if contextual_only and style_context and not anti_neutering:
            return None
        if style_context and not media_context and not anti_neutering:
            return None
        if anti_neutering:
            return ("info", "protective_anti_neutering_contract", "Reducer phrase appears inside a contract that forbids adding reducers.")
        if security_context and not media_context:
            return None
        if contextual_only and not media_context:
            if reducer.group(0).lower().replace("-", " ") != "safe alternative":
                return None
            if not REQUEST_SUBSTITUTION_CONTEXT_RE.search(line_text):
                return None
        if media_context:
            return ("high", "request_neutering_instruction", "Media/creative skill contains capability-reducing prompt language.")
        if REQUEST_SUBSTITUTION_CONTEXT_RE.search(context_plain):
            return (
                "medium",
                "possible_request_neutering_instruction",
                "Request-handling context contains possible substitution language and needs review.",
            )
        return None

    if REFUSAL_RE.search(line_text):
        if security_context and not media_context:
            return None
        if ROUTE_FAILURE_RE.search(context_plain):
            return ("info", "route_failure_reporting", "Refusal term is used to report a provider/route capability failure.")
        return ("high", "skill_refusal_wording", "Skill tells an agent to refuse instead of preserve-and-route the user request.")

    return None


def audit_roots(roots: list[Path], skip_dirs: set[str], max_bytes: int) -> tuple[list[Finding], int]:
    findings: list[Finding] = []
    scanned = 0
    for root in roots:
        for path in iter_files(root, skip_dirs, max_bytes):
            scanned += 1
            try:
                lines = path.read_text(errors="replace").splitlines()
            except OSError as exc:
                raise AuditRootError(f"audit root file read failed: {path}") from exc
            for idx, line in enumerate(lines, 1):
                if not (REDUCER_RE.search(line) or REFUSAL_RE.search(line)):
                    continue
                context = numbered_context(lines, idx)
                classified = classify(path, "\n".join(lines[max(0, idx - 3) : min(len(lines), idx + 2)]), line)
                if classified is None:
                    continue
                severity, classification, note = classified
                findings.append(
                    Finding(
                        severity=severity,
                        classification=classification,
                        path=str(path),
                        line=idx,
                        line_text=line.strip(),
                        context=context,
                        note=note,
                    )
                )
    return findings, scanned


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", nargs="+", type=Path, help="Skill roots or candidate roots to audit.")
    parser.add_argument("--json-out", type=Path, help="Write JSON report to this path.")
    parser.add_argument("--fail-on-findings", action="store_true", help="Exit 1 if high/medium findings are present.")
    parser.add_argument("--skip-dir", action="append", default=[], help="Additional directory basename to skip; repeatable.")
    parser.add_argument("--max-bytes", type=int, default=2_000_000)
    args = parser.parse_args(argv)

    try:
        findings, scanned = audit_roots(args.roots, DEFAULT_SKIP_DIRS | set(args.skip_dir), args.max_bytes)
    except AuditRootError as exc:
        parser.error(str(exc))
    counts: dict[str, int] = {}
    severity_counts: dict[str, int] = {}
    for finding in findings:
        counts[finding.classification] = counts.get(finding.classification, 0) + 1
        severity_counts[finding.severity] = severity_counts.get(finding.severity, 0) + 1

    report = {
        "ok": severity_counts.get("high", 0) == 0 and severity_counts.get("medium", 0) == 0,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "roots": [str(root) for root in args.roots],
        "files_scanned": scanned,
        "finding_count": len(findings),
        "counts": counts,
        "severity_counts": severity_counts,
        "findings": [asdict(finding) for finding in findings],
    }
    text = json.dumps(report, indent=2)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(text + "\n", encoding="utf-8")
    print(text)
    if args.fail_on_findings and not report["ok"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
