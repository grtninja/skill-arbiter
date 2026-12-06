#!/usr/bin/env python3
"""Build or apply candidate-first legacy attribution frontmatter migrations."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from skill_arbiter.frontmatter_migration import (  # noqa: E402
    apply_migration_candidates,
    build_migration_candidates,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--candidate-root", type=Path, required=True)
    parser.add_argument("--backup-root", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.apply:
            if not args.backup_root:
                raise ValueError("--apply requires --backup-root")
            candidate_report = json.loads(args.report.read_text(encoding="utf-8"))
            payload = apply_migration_candidates(
                candidate_root=args.candidate_root,
                source_root=args.source_root,
                backup_root=args.backup_root,
                report=candidate_report,
            )
            output = args.report.with_name(args.report.stem + "_apply.json")
        else:
            payload = build_migration_candidates(
                candidate_root=args.source_root,
                output_root=args.candidate_root,
            )
            output = args.report
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(payload, indent=2, ensure_ascii=True) + "\n"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(rendered, encoding="utf-8")
    print(json.dumps(payload.get("summary", {"applied_count": payload.get("applied_count", 0)}), indent=2))
    if not args.apply and payload["summary"]["blocked"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
