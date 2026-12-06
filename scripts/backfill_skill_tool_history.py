"""Backfill exact skill, plugin, connector, and tool evidence from Codex or ChatGPT history."""

from __future__ import annotations

from pathlib import Path
import argparse
import json
import os
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from skill_arbiter.capability_history import (  # noqa: E402
    backfill_capability_history,
    default_history_roots,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Incrementally backfill exact Codex/ChatGPT skill, plugin, connector, and tool events without storing raw payloads."
    )
    parser.add_argument(
        "--plugin-data",
        type=Path,
        default=Path(os.environ.get("SKILL_ARBITER_PLUGIN_DATA") or ROOT / ".runtime"),
    )
    parser.add_argument("--history-root", action="append", type=Path, default=[])
    parser.add_argument("--max-file-mib", type=int, default=256)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    plugin_data = args.plugin_data.expanduser().resolve()
    roots = [path.expanduser().resolve() for path in args.history_root]
    if not roots:
        roots = default_history_roots(ROOT, os.environ)
    result = backfill_capability_history(
        plugin_data / "capability-events.jsonl",
        roots,
        state_path=plugin_data / "capability-backfill-state.json",
        max_file_bytes=max(1, args.max_file_mib) * 1024 * 1024,
    )
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0 if not result["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
