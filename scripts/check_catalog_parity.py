#!/usr/bin/env python3
"""Check SPC execution-catalog parity against the Arbiter admitted set.

Following the ``scripts/audit_repo_skill_admission_parity.py`` pattern:
argparse CLI, JSON report on stdout, optional ``--json-out`` file, and
fail-closed exit codes.

Inputs:
  --governance PATH        SPC ``evidence/skill_arbiter_governance.json``
                           (its control_state.whitelist + immutable is the
                           catalog approved set).
  --whitelist-file PATH    Live ``.whitelist.local`` (repeatable).
  --immutable-file PATH    Live ``.immutable.local`` (repeatable).
  --admitted-file PATH     Any other newline-per-name admitted list
                           (repeatable; same union semantics).

Exit codes: 0 = sets identical and governance passing; 1 = mismatch or
any fail-closed condition (including an empty side); 2 = an input could
not be read or no admitted source was supplied (refusing to pass on
missing evidence is itself fail-closed).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from skill_arbiter.catalog_parity import (  # noqa: E402
    check_catalog_parity,
    governance_approved_set,
    load_governance,
    read_name_file,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--governance", type=Path, required=True)
    parser.add_argument("--whitelist-file", type=Path, action="append", default=[])
    parser.add_argument("--immutable-file", type=Path, action="append", default=[])
    parser.add_argument("--admitted-file", type=Path, action="append", default=[])
    parser.add_argument("--json-out", type=Path)
    args = parser.parse_args(argv)

    admitted_sources = args.whitelist_file + args.immutable_file + args.admitted_file
    if not admitted_sources:
        print(
            "error: no admitted source supplied; pass --whitelist-file, "
            "--immutable-file, or --admitted-file",
            file=sys.stderr,
        )
        return 2
    try:
        governance = load_governance(args.governance)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    admitted: set[str] = set()
    for path in admitted_sources:
        admitted.update(read_name_file(path))
    report = check_catalog_parity(
        catalog_approved=governance_approved_set(governance),
        admitted=sorted(admitted),
        governance_pass=bool(governance.get("pass", False)) if "pass" in governance else None,
    )
    report["governance_path"] = str(args.governance)
    report["governance_pass"] = governance.get("pass")
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
