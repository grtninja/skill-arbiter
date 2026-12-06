"""Dependency-free stdio MCP server for Skill Arbiter routing and capability analytics."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable
import json
import os
import sys

PLUGIN_ROOT = Path(os.environ.get("SKILL_ARBITER_PLUGIN_ROOT") or Path(__file__).resolve().parents[1]).resolve()
PLUGIN_DATA = Path(os.environ.get("SKILL_ARBITER_PLUGIN_DATA") or PLUGIN_ROOT / ".runtime").resolve()
sys.path.insert(0, str(PLUGIN_ROOT))

from skill_arbiter.capability_history import (  # noqa: E402
    backfill_capability_history,
    default_history_roots,
)
from skill_arbiter.capability_ledger import (  # noqa: E402
    capability_analytics,
    load_capability_events,
    redact_text,
)
from skill_arbiter.gateway_admission import gate_skills  # noqa: E402
from skill_arbiter.skill_router import (  # noqa: E402
    append_usage_event,
    default_skill_roots,
    discover_skills,
    load_routing_events,
    route_prompt,
    routing_analytics,
)

ROUTING_PATH = PLUGIN_DATA / "skill-routing-events.jsonl"
CAPABILITY_PATH = PLUGIN_DATA / "capability-events.jsonl"
BACKFILL_STATE_PATH = PLUGIN_DATA / "capability-backfill-state.json"


def _select(arguments: dict[str, Any]) -> dict[str, Any]:
    prompt = str(arguments.get("prompt") or "")
    max_skills = int(arguments.get("max_skills") or 8)
    return route_prompt(prompt, PLUGIN_ROOT, env=os.environ, max_skills=max_skills).to_dict()


def _gate_skill(arguments: dict[str, Any]) -> dict[str, Any]:
    names = [str(value) for value in arguments.get("skills") or []]
    single = str(arguments.get("skill") or "").strip()
    if single:
        names.append(single)
    verdict = gate_skills(names, PLUGIN_ROOT, env=os.environ)
    return verdict.to_dict()


def _routing_analytics(arguments: dict[str, Any]) -> dict[str, Any]:
    del arguments
    return routing_analytics(ROUTING_PATH)


def _routing_events(arguments: dict[str, Any]) -> dict[str, Any]:
    limit = int(arguments.get("limit") or 100)
    return {"events": load_routing_events(ROUTING_PATH, limit=limit)}


def _capability_analytics(arguments: dict[str, Any]) -> dict[str, Any]:
    del arguments
    return capability_analytics(CAPABILITY_PATH, routing_path=ROUTING_PATH)


def _capability_events(arguments: dict[str, Any]) -> dict[str, Any]:
    limit = int(arguments.get("limit") or 100)
    return {"events": load_capability_events(CAPABILITY_PATH, limit=limit)}


def _backfill(arguments: dict[str, Any]) -> dict[str, Any]:
    raw_roots = arguments.get("history_roots") or []
    roots = [Path(str(value)).expanduser().resolve() for value in raw_roots if str(value).strip()]
    if not roots:
        roots = default_history_roots(PLUGIN_ROOT, os.environ)
    max_file_mib = max(1, min(4096, int(arguments.get("max_file_mib") or 256)))
    return backfill_capability_history(
        CAPABILITY_PATH,
        roots,
        state_path=BACKFILL_STATE_PATH,
        max_file_bytes=max_file_mib * 1024 * 1024,
    )


def _catalog(arguments: dict[str, Any]) -> dict[str, Any]:
    query = str(arguments.get("query") or "").casefold()
    limit = max(1, min(500, int(arguments.get("limit") or 100)))
    skills, discovered, missing = discover_skills(default_skill_roots(PLUGIN_ROOT, os.environ))
    if query:
        skills = [item for item in skills if query in item.name.casefold() or query in item.description.casefold()]
    return {
        "skills": [item.to_public_dict() for item in skills[:limit]],
        "considered_count": len(skills),
        "discovered_roots": list(discovered),
        "missing_roots": list(missing),
    }


def _record_usage(arguments: dict[str, Any]) -> dict[str, Any]:
    return append_usage_event(
        ROUTING_PATH,
        session_id=str(arguments.get("session_id") or ""),
        turn_id=str(arguments.get("turn_id") or ""),
        used_skills=[str(value) for value in arguments.get("used_skills") or []],
        skipped_skills={str(key): str(value) for key, value in (arguments.get("skipped_skills") or {}).items()},
        model=str(arguments.get("model") or ""),
        agent_id=str(arguments.get("agent_id") or ""),
    )


READ_ONLY = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True}
LOCAL_WRITE = {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False}
IDEMPOTENT_LOCAL_WRITE = {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True}

TOOLS: dict[str, tuple[str, dict[str, Any], dict[str, bool], Callable[[dict[str, Any]], dict[str, Any]]]] = {
    "skill_router_select": (
        "Rank installed skills for a task and explain every selected skill. No manual $skill invocation is required.",
        {"type": "object", "properties": {"prompt": {"type": "string"}, "max_skills": {"type": "integer", "minimum": 1, "maximum": 24, "default": 8}}, "required": ["prompt"], "additionalProperties": False},
        READ_ONLY,
        _select,
    ),
    "skill_router_gate_skill": (
        "Admission-gate one or more skills before running them on a host without the Codex hook (e.g. the OpenClaw gateway). Admitted skills may run; denied skills must not run, degraded or otherwise. Unknown skills and an undiscoverable catalog deny. This verdict is a gate, not a warning.",
        {"type": "object", "properties": {"skill": {"type": "string", "default": ""}, "skills": {"type": "array", "items": {"type": "string"}}}, "additionalProperties": False},
        READ_ONLY,
        _gate_skill,
    ),
    "skill_router_analytics": (
        "Return skill consideration, selection, usage-receipt, skip, and routing-error analytics.",
        {"type": "object", "properties": {}, "additionalProperties": False},
        READ_ONLY,
        _routing_analytics,
    ),
    "skill_router_events": (
        "Return recent user-visible skill-routing telemetry events.",
        {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 5000, "default": 100}}, "additionalProperties": False},
        READ_ONLY,
        _routing_events,
    ),
    "skill_router_capability_analytics": (
        "Return full-chain counts for exact skill invocations, plugin uses, connector uses, GitHub, MCP, and tool calls, summary-only lower bounds, and tool calls that lacked skill context.",
        {"type": "object", "properties": {}, "additionalProperties": False},
        READ_ONLY,
        _capability_analytics,
    ),
    "skill_router_capability_events": (
        "Return recent safe capability events across skill, plugin, connector, and tool layers.",
        {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 2000000, "default": 100}}, "additionalProperties": False},
        READ_ONLY,
        _capability_events,
    ),
    "skill_router_backfill_history": (
        "Incrementally import exact historical Codex analytics, Codex rollout, and ChatGPT transcript events without storing raw prompts, tool inputs, outputs, or local paths.",
        {"type": "object", "properties": {"history_roots": {"type": "array", "items": {"type": "string"}}, "max_file_mib": {"type": "integer", "minimum": 1, "maximum": 4096, "default": 256}}, "additionalProperties": False},
        IDEMPOTENT_LOCAL_WRITE,
        _backfill,
    ),
    "skill_router_catalog": (
        "Search the admitted installed/plugin skill catalog seen by the automatic router.",
        {"type": "object", "properties": {"query": {"type": "string", "default": ""}, "limit": {"type": "integer", "minimum": 1, "maximum": 500, "default": 100}}, "additionalProperties": False},
        READ_ONLY,
        _catalog,
    ),
    "skill_router_record_usage": (
        "Record which automatically selected skills the agent actually loaded and why any selected skill was skipped.",
        {"type": "object", "properties": {"session_id": {"type": "string"}, "turn_id": {"type": "string"}, "used_skills": {"type": "array", "items": {"type": "string"}}, "skipped_skills": {"type": "object", "additionalProperties": {"type": "string"}}, "model": {"type": "string", "default": ""}, "agent_id": {"type": "string", "default": ""}}, "required": ["session_id", "turn_id", "used_skills"], "additionalProperties": False},
        LOCAL_WRITE,
        _record_usage,
    ),
}


def _tool_list() -> list[dict[str, Any]]:
    return [
        {"name": name, "description": description, "inputSchema": schema, "annotations": annotations}
        for name, (description, schema, annotations, _) in TOOLS.items()
    ]


def handle_message(message: dict[str, Any]) -> dict[str, Any] | None:
    request_id = message.get("id")
    method = message.get("method")
    if request_id is None:
        return None
    if method == "initialize":
        requested = str((message.get("params") or {}).get("protocolVersion") or "")
        supported = {"2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25", "2026-07-28"}
        version = requested if requested in supported else "2025-11-25"
        result = {"protocolVersion": version, "capabilities": {"tools": {"listChanged": False}}, "serverInfo": {"name": "skill-arbiter-auto-router", "version": "0.2.45"}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": _tool_list()}
    elif method == "tools/call":
        params = message.get("params") or {}
        name = str(params.get("name") or "")
        arguments = params.get("arguments") or {}
        try:
            handler = TOOLS[name][3]
            value = handler(dict(arguments))
            result = {"content": [{"type": "text", "text": json.dumps(value, sort_keys=True)}], "structuredContent": value, "isError": False}
        except Exception as exc:
            result = {"content": [{"type": "text", "text": redact_text(f"{type(exc).__name__}: {exc}")}], "isError": True}
    else:
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": f"method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def main() -> int:
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
            response = handle_message(message)
            if response is not None:
                sys.stdout.write(json.dumps(response, sort_keys=True, separators=(",", ":")) + "\n")
                sys.stdout.flush()
        except Exception as exc:
            sys.stderr.write(f"skill-router-mcp: {type(exc).__name__}\n")
            sys.stderr.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
