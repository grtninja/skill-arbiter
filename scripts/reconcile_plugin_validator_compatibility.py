#!/usr/bin/env python3
"""Reconcile official plugin-validator failures with live vendor schema extensions."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from skill_arbiter.plugin_compatibility import reconcile  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    parser.add_argument("--fail-on-blocking-enabled", action="store_true")
    args = parser.parse_args()

    source = json.loads(args.input.read_text(encoding="utf-8-sig"))
    payload = reconcile(source)
    payload["generated_at"] = datetime.now(timezone.utc).isoformat()
    payload["source_path"] = str(args.input.resolve())
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload["summary"], indent=2, sort_keys=True))
    return 1 if args.fail_on_blocking_enabled and not payload["ok"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
