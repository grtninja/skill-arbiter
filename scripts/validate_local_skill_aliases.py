#!/usr/bin/env python3
"""Validate additive local skill namespacing and intentional duplicate mirrors."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from skill_arbiter.local_skill_aliases import (  # noqa: E402
    LocalSkillAliasError,
    build_exclusions,
    build_overrides,
    validate_local_skill_aliases,
)


DEFAULT_REGISTRY = (
    REPO_ROOT
    / "skill-candidates"
    / "starframe-local-skill-alias-governance"
    / "references"
    / "local-skill-alias-registry.json"
)


def _default_skills_root() -> Path:
    codex_home = os.environ.get("CODEX_HOME")
    return Path(codex_home).expanduser() / "skills" if codex_home else Path.home() / ".codex" / "skills"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skills-root", type=Path, default=_default_skills_root())
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument(
        "--override",
        action="append",
        default=[],
        metavar="RELATIVE_PATH=SOURCE_PATH",
        help="Validate a candidate file in place of a logical live file without mutating the live tree.",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="RELATIVE_SKILL_PATH",
        help="Simulate removal of a legacy logical SKILL.md during a candidate relocation.",
    )
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--print-json", action="store_true")
    return parser


def main() -> int:
    args = _parser().parse_args()
    try:
        overrides = build_overrides(args.skills_root, args.override)
        exclusions = build_exclusions(args.skills_root, args.exclude)
        report = validate_local_skill_aliases(
            skills_root=args.skills_root,
            registry_path=args.registry,
            overrides=overrides,
            excluded_paths=exclusions,
        )
    except (OSError, UnicodeError, json.JSONDecodeError, LocalSkillAliasError) as exc:
        print(f"validate_local_skill_aliases: {exc}", file=sys.stderr)
        return 2
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if args.print_json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        summary = report["summary"]
        print(
            "local_skill_aliases: "
            f"passed={report['passed']} "
            f"skills={summary['skill_entrypoints']} "
            f"duplicates={summary['duplicate_name_groups']} "
            f"namespaced={summary['registered_namespaced_overlays']} "
            f"findings={summary['finding_count']}"
        )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
