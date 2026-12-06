#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from skill_arbiter.candidate_validation import validate_candidate_root  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the current creator quick validator over every repo-owned skill candidate in UTF-8 mode."
    )
    parser.add_argument("--candidate-root", type=Path, default=REPO_ROOT / "skill-candidates")
    parser.add_argument("--validator", type=Path, required=True)
    parser.add_argument("--timeout-seconds", type=float, default=30.0)
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--fail-on-failure", action="store_true")
    args = parser.parse_args()

    try:
        payload = validate_candidate_root(
            candidate_root=args.candidate_root,
            validator=args.validator,
            timeout_seconds=args.timeout_seconds,
        )
    except (FileNotFoundError, ValueError) as exc:
        parser.error(str(exc))

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=True))
    return 1 if args.fail_on_failure and not payload["passed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
