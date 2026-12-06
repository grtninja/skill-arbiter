#!/usr/bin/env python3
"""Compare repo-owned skill candidates with live Windows install/admission state."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from skill_arbiter.candidate_parity import audit_candidate_live_parity  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-root", type=Path, required=True)
    parser.add_argument("--live-root", type=Path, required=True)
    parser.add_argument("--include-skill", action="append", default=[])
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--fail-on-broken", action="store_true")
    parser.add_argument("--fail-on-semantic-conflict", action="store_true")
    args = parser.parse_args()
    try:
        payload = audit_candidate_live_parity(
            candidate_root=args.candidate_root,
            live_root=args.live_root,
            include_names=args.include_skill,
        )
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(payload, indent=2, ensure_ascii=True) + "\n"
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(rendered, encoding="utf-8")
    print(json.dumps(payload["summary"], indent=2, ensure_ascii=True))
    if args.fail_on_broken:
        broken = {"broken_candidate", "broken_live_install"}
        if any(row["status"] in broken for row in payload["candidates"]):
            return 1
    if args.fail_on_semantic_conflict:
        if any(row["lifecycle_semantic_conflicts"] for row in payload["candidates"]):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
