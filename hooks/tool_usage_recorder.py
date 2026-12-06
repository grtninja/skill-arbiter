"""Codex PostToolUse hook that records one safe capability event per tool call."""

from __future__ import annotations

from pathlib import Path
import json
import sys


def main() -> int:
    plugin_root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    plugin_data = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else plugin_root / ".runtime"
    sys.path.insert(0, str(plugin_root))
    from skill_arbiter.capability_ledger import append_post_tool_use_event

    hook_input = json.load(sys.stdin)
    try:
        append_post_tool_use_event(plugin_data / "capability-events.jsonl", hook_input)
        output = {
            "continue": True,
            "suppressOutput": True,
            "hookSpecificOutput": {"hookEventName": "PostToolUse"},
        }
    except Exception as exc:
        # Telemetry failure must remain visible to the host without blocking or
        # rewriting the completed tool result.
        output = {
            "continue": True,
            "suppressOutput": False,
            "systemMessage": f"Skill Arbiter capability telemetry failed: {type(exc).__name__}",
            "hookSpecificOutput": {"hookEventName": "PostToolUse"},
        }
    json.dump(output, sys.stdout, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
