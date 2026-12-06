"""Codex UserPromptSubmit hook for automatic skill routing."""

from __future__ import annotations

from pathlib import Path
import json
import os
import sys


def main() -> int:
    plugin_root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    plugin_data = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else plugin_root / ".runtime"
    sys.path.insert(0, str(plugin_root))
    from skill_arbiter.skill_router import (
        RoutingResult,
        append_routing_event,
        route_prompt,
        routing_context,
        sha256_text,
        utc_now,
    )

    hook_input = json.load(sys.stdin)
    prompt = str(hook_input.get("prompt") or "")
    telemetry_path = plugin_data / "skill-routing-events.jsonl"
    try:
        result = route_prompt(prompt, plugin_root, env=os.environ)
        append_routing_event(
            telemetry_path,
            result,
            hook_input=hook_input,
            store_prompt=str(os.environ.get("SKILL_ARBITER_ROUTER_STORE_PROMPT", "")).lower() in {"1", "true", "yes", "on"},
        )
        context = routing_context(result)
    except Exception as exc:
        result = RoutingResult(
            prompt_sha256=sha256_text(prompt),
            considered_count=0,
            selected=(),
            discovered_roots=(),
            missing_roots=("router-error",),
            generated_at=utc_now(),
        )
        try:
            append_routing_event(telemetry_path, result, hook_input=hook_input, error=f"{type(exc).__name__}: {exc}")
        except Exception:
            pass
        context = (
            "Skill Arbiter automatic routing failed visibly. Do not assume no skills exist and do not ask the user "
            f"to manually invoke hundreds of skills. Inspect installed skill discovery. Error: {type(exc).__name__}."
        )
    output = {
        "continue": True,
        "suppressOutput": True,
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": context,
        },
    }
    json.dump(output, sys.stdout, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
