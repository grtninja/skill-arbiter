#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, re
from pathlib import Path

PATTERNS = [
    ("high", "windows_user_path", re.compile(r"C:[\\/]Users[\\/]Eddie", re.I), "Use repo-relative paths or omit local machine path."),
    ("high", "wsl_user_path", re.compile(r"/(mnt/c/Users/Eddie|home/eddie)(/|\\b)", re.I), "Use repo-relative paths or omit local machine path."),
    ("high", "codex_private_path", re.compile(r"\.codex[\\/](worktrees|workstreams|sessions|memories)", re.I), "Keep Codex workstream/session paths in private ledger only."),
    ("medium", "private_starframe_rationale", re.compile(r"\b(STARFRAME|PennyGPT|PennyCodex|PC Control|Soundwave3|Cybertron_Core|ShockwaveITX)\b", re.I), "Replace private rationale with public repo facts or official docs."),
    ("medium", "internal_coordination", re.compile(r"\b(multi[- ]machine|internal conversation|private ledger|machine PR contract|local rescue|rescue branch)\b", re.I), "Keep internal coordination in private ledgers only."),
    ("high", "credential_hint", re.compile(r"\b(token|secret|api[_-]?key|password)\s*[:=]", re.I), "Remove possible credentials or redact before public use."),
]
ORDER = {"low": 1, "medium": 2, "high": 3}

def main() -> int:
    ap = argparse.ArgumentParser(description="Sanitize public PR text drafts")
    ap.add_argument("--input", required=True)
    ap.add_argument("--json-out")
    ap.add_argument("--fail-on-high", action="store_true")
    args = ap.parse_args()
    text = Path(args.input).read_text(encoding="utf-8", errors="replace")
    findings = []
    for severity, cls, rx, replacement in PATTERNS:
        for m in rx.finditer(text):
            findings.append({
                "severity": severity,
                "class": cls,
                "span": [m.start(), m.end()],
                "match": m.group(0)[:160],
                "candidate_replacement": replacement,
            })
    high = sum(1 for f in findings if f["severity"] == "high")
    medium = sum(1 for f in findings if f["severity"] == "medium")
    payload = {"ok": high == 0, "high_count": high, "medium_count": medium, "finding_count": len(findings), "findings": findings}
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 2 if args.fail_on_high and high else 0

if __name__ == "__main__":
    raise SystemExit(main())
