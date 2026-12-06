#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from skill_arbiter.skill_metadata_compat import (  # noqa: E402
    REPORT_SCHEMA,
    MetadataCompatibilityError,
    validate_skill_metadata,
)


DEFAULT_PROFILES = (
    REPO_ROOT
    / "skill-candidates"
    / "starframe-upstream-skill-metadata-compatibility"
    / "references"
    / "compatibility-profiles.json"
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate upstream skill frontmatter without stripping provenance metadata."
    )
    parser.add_argument("--skill-path", action="append", type=Path, required=True)
    parser.add_argument("--profile", required=True)
    parser.add_argument("--profile-file", type=Path, default=DEFAULT_PROFILES)
    parser.add_argument("--expected-sha256", help="Expected SHA-256 for a single --skill-path.")
    parser.add_argument("--include-template", action="store_true")
    parser.add_argument("--require-template", action="store_true")
    parser.add_argument("--require-no-runtime-sensitive", action="store_true")
    parser.add_argument("--json-out", type=Path)
    return parser


def build_report(args: argparse.Namespace) -> dict[str, object]:
    if args.expected_sha256 and len(args.skill_path) != 1:
        raise MetadataCompatibilityError("--expected-sha256 requires exactly one --skill-path")

    rows: list[dict[str, object]] = []
    pair_checks: list[dict[str, object]] = []
    for raw_path in args.skill_path:
        root = raw_path.resolve()
        primary = root / "SKILL.md" if root.is_dir() else root
        rows.append(
            validate_skill_metadata(
                primary,
                profile_name=args.profile,
                profiles_path=args.profile_file.resolve(),
                expected_sha256=args.expected_sha256,
                require_no_runtime_sensitive=args.require_no_runtime_sensitive,
            )
        )

        if args.include_template:
            template = root / "SKILL.md.tmpl" if root.is_dir() else primary.with_name("SKILL.md.tmpl")
            if template.is_file():
                template_row = validate_skill_metadata(
                    template,
                    profile_name=args.profile,
                    profiles_path=args.profile_file.resolve(),
                    require_no_runtime_sensitive=args.require_no_runtime_sensitive,
                )
                rows.append(template_row)
                pair_checks.append(
                    {
                        "generated": str(primary),
                        "template": str(template),
                        "name_matches": rows[-2].get("name") == template_row.get("name"),
                        "profile_matches": rows[-2].get("profile") == template_row.get("profile"),
                    }
                )
            else:
                pair_checks.append(
                    {
                        "generated": str(primary),
                        "template": str(template),
                        "name_matches": False,
                        "profile_matches": False,
                        "error": "template missing",
                    }
                )

    pair_passed = all(
        row.get("name_matches") and row.get("profile_matches") and not row.get("error")
        for row in pair_checks
    )
    if not pair_checks:
        pair_passed = not args.require_template
    elif not args.require_template:
        pair_passed = all(not row.get("error") for row in pair_checks) and pair_passed

    passed = all(bool(row.get("passed")) for row in rows) and pair_passed
    return {
        "schema": REPORT_SCHEMA,
        "generated_at": _utc_now(),
        "profile_file": str(args.profile_file.resolve()),
        "profile": args.profile,
        "schema_validation_only": True,
        "execution_or_tool_permission_widening": False,
        "summary": {
            "files_scanned": len(rows),
            "passed_files": sum(1 for row in rows if row.get("passed")),
            "failed_files": sum(1 for row in rows if not row.get("passed")),
            "runtime_sensitive_files": sum(
                1 for row in rows if row.get("runtime_sensitive_keys_present")
            ),
            "pair_checks": len(pair_checks),
            "pair_checks_passed": pair_passed,
        },
        "passed": passed,
        "rows": rows,
        "generated_template_pairs": pair_checks,
    }


def main() -> int:
    args = _parser().parse_args()
    try:
        payload = build_report(args)
    except (OSError, json.JSONDecodeError, MetadataCompatibilityError) as exc:
        payload = {
            "schema": REPORT_SCHEMA,
            "generated_at": _utc_now(),
            "passed": False,
            "fatal_error": str(exc),
        }
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0 if payload.get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())
