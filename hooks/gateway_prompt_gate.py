"""Stdio admission gate for agent hosts without a Codex UserPromptSubmit hook.

Intended caller: the OpenClaw gateway's agent host, which can spawn a
subprocess (or load the Arbiter MCP server) but runs no Arbiter hook
before its turns. This script invents no gateway API: it reads one JSON
object on stdin and writes one JSON verdict on stdout.

Input:  {"prompt": "...", "requested_skills": ["name", ...]}
Output: the ``gate_prompt`` verdict (routing over the admitted set plus
        a per-requested-skill admitted/denied decision).

Exit codes (the host enforces them; a verdict alone enforces nothing):

- 0 — every explicitly requested skill is admitted (or none requested);
- 2 — at least one requested skill is denied, or the gate itself failed.
  Denied means DO NOT RUN the skill, degraded or otherwise — not "warn
  and continue".
- 1 — malformed input (no prompt string, unreadable JSON). Still fail
  closed: the caller must treat exit 1 the same as a denial.

Usage: python3 hooks/gateway_prompt_gate.py <plugin-root> [plugin-data]
The plugin-data argument is accepted for symmetry with
``skill_auto_router.py`` and currently unused: this gate writes no
telemetry itself. Hosts that want usage receipts call the MCP tool
``skill_router_record_usage`` after running an admitted skill.
"""

from __future__ import annotations

from pathlib import Path
import json
import os
import sys


def main() -> int:
    plugin_root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(plugin_root))
    # Fallback so the gate's own code resolves even when the caller passes
    # a data-only root: the caller root still wins when it carries the code.
    sys.path.insert(1, str(Path(__file__).resolve().parents[1]))
    try:
        request = json.load(sys.stdin)
    except Exception as exc:
        json.dump({"schema": "starframe.gateway-admission.verdict.v1", "error": f"malformed gate input: {type(exc).__name__}", "may_proceed": False}, sys.stdout, sort_keys=True)
        sys.stdout.write("\n")
        return 1
    if not isinstance(request, dict) or not isinstance(request.get("prompt"), str):
        json.dump({"schema": "starframe.gateway-admission.verdict.v1", "error": "gate input must be an object with a string 'prompt'", "may_proceed": False}, sys.stdout, sort_keys=True)
        sys.stdout.write("\n")
        return 1
    try:
        from skill_arbiter.gateway_admission import gate_prompt

        verdict = gate_prompt(
            request["prompt"],
            plugin_root,
            env=os.environ,
            requested_skills=[str(value) for value in request.get("requested_skills") or []],
        )
    except Exception as exc:
        json.dump({"schema": "starframe.gateway-admission.verdict.v1", "error": f"{type(exc).__name__}: {exc}", "may_proceed": False}, sys.stdout, sort_keys=True)
        sys.stdout.write("\n")
        return 2
    json.dump(verdict, sys.stdout, sort_keys=True)
    sys.stdout.write("\n")
    return 0 if verdict["may_proceed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
