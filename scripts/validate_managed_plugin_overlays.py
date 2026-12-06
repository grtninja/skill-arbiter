#!/usr/bin/env python3
"""Validate source-hash-bound STARFRAME overlays for managed plugin skills."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from skill_arbiter.plugin_overlays import validate_overlay_registry  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--skills-root", type=Path, required=True)
    parser.add_argument("--plugin-cache", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--require-exposed-name", action="append", default=[])
    parser.add_argument(
        "--allow-unpinned-candidate",
        action="store_true",
        help="Validate candidate structure before whitelist/immutable admission.",
    )
    parser.add_argument("--json-out", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        payload = validate_overlay_registry(
            registry_path=args.registry,
            skills_root=args.skills_root,
            plugin_cache=args.plugin_cache,
            config_path=args.config,
            require_admitted_state=not args.allow_unpinned_candidate,
            required_exposed_names=args.require_exposed_name,
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(payload, indent=2, ensure_ascii=True) + "\n"
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if payload["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
