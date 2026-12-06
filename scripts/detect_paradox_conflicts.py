#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from skill_arbiter.paradox import analyze_packet  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Detect stale, contradictory, mutually exclusive, or self-negating "
            "claims and emit a bounded resolution."
        )
    )
    parser.add_argument("packet", help="JSON claim packet")
    parser.add_argument("--json-out", help="optional output path")
    parser.add_argument(
        "--expect-code",
        action="append",
        default=[],
        help=(
            "Expected finding code. Repeat for multiple codes. In expectation "
            "mode the command passes only when observed codes exactly match."
        ),
    )
    args = parser.parse_args()

    payload = json.loads(Path(args.packet).read_text(encoding="utf-8"))
    result = analyze_packet(payload)

    if args.expect_code:
        expected = set(args.expect_code)
        observed = {finding["code"] for finding in result["findings"]}
        result["expectation"] = {
            "expected_codes": sorted(expected),
            "observed_codes": sorted(observed),
            "missing_codes": sorted(expected - observed),
            "unexpected_codes": sorted(observed - expected),
            "matched": observed == expected,
        }

    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    print(rendered)

    if args.json_out:
        Path(args.json_out).write_text(rendered + "\n", encoding="utf-8")

    if args.expect_code:
        return 0 if result["expectation"]["matched"] else 2
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
