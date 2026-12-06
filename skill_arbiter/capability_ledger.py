"""Full-chain capability accounting for Skill Arbiter.

Skill selection, skill invocation, plugin use, connector use, and individual tool
calls are different layers. This module preserves those distinctions while also
producing a lower-bound aggregate for the operator. It records live Codex
PostToolUse receipts and backfills exact events from Codex analytics captures and
rollout JSONL without storing raw tool inputs, outputs, prompts, or local paths.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping, Sequence
import hashlib
import json
import os
import re
import time
import uuid

SECRET_PATTERNS = (
    re.compile(r"(?i)\b(?:api[_-]?key|access[_-]?token|refresh[_-]?token|secret|password)\s*[:=]\s*[^\s,;]+"),
    re.compile(r"\b(?:ghp|github_pat|sk|xox[baprs]-)[A-Za-z0-9_\-]{12,}\b", re.I),
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{12,}", re.I),
)

ANALYTICS_TOOL_EVENT_TYPES = {
    "codex_mcp_tool_call_event": "connector_tool",
    "codex_dynamic_tool_call_event": "dynamic_tool",
    "codex_control_tool_call_event": "builtin_tool",
    "codex_command_execution_event": "shell_tool",
    "codex_file_change_event": "file_tool",
    "codex_web_search_event": "web_search",
    "codex_image_generation_event": "image_generation",
    "codex_collab_agent_tool_call_event": "subagent_tool",
}
TOOL_LAYERS = {
    "connector_tool",
    "dynamic_tool",
    "builtin_tool",
    "shell_tool",
    "file_tool",
    "web_search",
    "computer_use",
    "image_generation",
    "subagent_tool",
}
SUMMARY_COUNT_FIELDS = (
    "total_tool_call_count",
    "shell_command_count",
    "file_change_count",
    "mcp_tool_call_count",
    "dynamic_tool_call_count",
    "subagent_tool_call_count",
    "web_search_count",
    "image_generation_count",
)
BUILTIN_NAMESPACES = {
    "container",
    "python",
    "python_user_visible",
    "web",
    "image_gen",
    "computer",
    "browser",
    "shell",
    "apply_patch",
    "codex",
}
KNOWN_CONNECTOR_NAMES = {
    "api_tool",
    "canva",
    "dropbox",
    "figma",
    "finances",
    "github",
    "gmail",
    "google_calendar",
    "google_contacts",
    "google_drive",
    "hugging_face",
    "indeed",
    "microsoft_outlook_calendar",
    "microsoft_outlook_email",
    "microsoft_sharepoint",
    "openai_platform",
    "plugin_management",
    "stripe",
    "zoom",
    "files",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def redact_text(value: str) -> str:
    result = value
    for pattern in SECRET_PATTERNS:
        result = pattern.sub("[REDACTED]", result)
    return result


def _canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str).encode("utf-8")


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_value(value: Any) -> str:
    return _sha256_bytes(_canonical_json(value))


def _sha256_text(value: str) -> str:
    return _sha256_bytes(value.encode("utf-8", errors="replace"))


def _clean_string(value: Any) -> str:
    return str(value or "").strip()


def _first(mapping: Mapping[str, Any], *names: str) -> Any:
    for name in names:
        if name in mapping and mapping[name] is not None:
            return mapping[name]
    return None


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _normalized_status(value: Any, response: Any = None) -> str:
    status = _clean_string(value).casefold()
    if status in {"failed", "failure", "error", "errored", "cancelled", "canceled", "blocked", "denied"}:
        return "failed"
    if status in {"in_progress", "started", "running", "pending"}:
        return "started"
    if status in {"completed", "complete", "success", "succeeded", "ok", "done"}:
        return "succeeded"
    response_map = _mapping(response)
    if response_map.get("isError") is True or response_map.get("is_error") is True:
        return "failed"
    if response_map.get("error") not in (None, False, "", {}):
        return "failed"
    nested = _mapping(response_map.get("result"))
    if nested.get("isError") is True or nested.get("is_error") is True:
        return "failed"
    return "succeeded"


def _split_tool_name(tool_name: str) -> tuple[str | None, str, str]:
    """Return provider, operation, and accounting layer for one tool name."""

    raw = tool_name.strip()
    lowered = raw.casefold()
    if lowered.startswith("mcp__"):
        parts = raw.split("__")
        if len(parts) >= 3:
            return parts[1], "__".join(parts[2:]), "connector_tool"
    if lowered.startswith("mcp."):
        parts = raw.split(".", 2)
        if len(parts) == 3:
            return parts[1], parts[2], "connector_tool"
    if lowered.startswith("functions."):
        raw = raw[len("functions.") :]
        lowered = raw.casefold()
    if "." in raw:
        namespace, operation = raw.split(".", 1)
        namespace_key = namespace.casefold()
        if namespace_key == "web":
            return "web", operation, "web_search" if "search" in operation.casefold() else "builtin_tool"
        if namespace_key == "image_gen":
            return "image_gen", operation, "image_generation"
        if namespace_key in {"computer", "browser"}:
            return namespace, operation, "computer_use"
        if namespace_key in {"container", "python", "python_user_visible", "shell", "apply_patch", "codex"}:
            layer = "shell_tool" if namespace_key in {"container", "shell"} else "builtin_tool"
            if namespace_key == "apply_patch":
                layer = "file_tool"
            return namespace, operation, layer
        if namespace_key in KNOWN_CONNECTOR_NAMES or namespace[:1].isupper():
            return namespace, operation, "connector_tool"
        return namespace, operation, "dynamic_tool"
    if lowered in {"web_search", "search_query", "web.run"} or "web_search" in lowered:
        return "web", raw, "web_search"
    if lowered in {"computer", "computer_use", "browser_use"} or "computer" in lowered:
        return "computer", raw, "computer_use"
    if "image_generation" in lowered or lowered.startswith("image_gen"):
        return "image_gen", raw, "image_generation"
    if lowered in {"shell", "exec_command", "run_command", "local_shell"}:
        return "shell", raw, "shell_tool"
    if lowered in {"apply_patch", "write_file", "edit_file", "file_change"}:
        return "builtin", raw, "file_tool"
    return None, raw, "builtin_tool"


def _base_event(
    *,
    source_kind: str,
    source_event_id: str,
    evidence_grade: str,
    layer: str,
    recorded_at: str | None = None,
    session_id: str | None = None,
    thread_id: str | None = None,
    turn_id: str | None = None,
    agent_id: str | None = None,
    agent_type: str | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    return {
        "schema": "starframe.capability.event.v1",
        "event_id": str(uuid.uuid4()),
        "recorded_at": recorded_at or utc_now(),
        "source_kind": source_kind,
        "source_event_id": source_event_id,
        "evidence_grade": evidence_grade,
        "layer": layer,
        "session_id": _clean_string(session_id),
        "thread_id": _clean_string(thread_id),
        "turn_id": _clean_string(turn_id),
        "agent_id": _clean_string(agent_id),
        "agent_type": _clean_string(agent_type),
        "model": _clean_string(model),
        "skill_name": None,
        "plugin_id": None,
        "plugin_name": None,
        "provider_name": None,
        "operation_name": None,
        "tool_name": None,
        "tool_use_id": None,
        "invocation_type": None,
        "status": None,
        "input_sha256": None,
        "response_sha256": None,
        "cwd_sha256": None,
        "transcript_path_sha256": None,
        "source_path_sha256": None,
        "source_line": None,
        "declared_counts": None,
        "visibility": "USER_VISIBLE",
    }


def _lock(path: Path, timeout_seconds: float = 5.0) -> Path:
    lock = path.with_suffix(path.suffix + ".lock")
    deadline = time.monotonic() + timeout_seconds
    lock.parent.mkdir(parents=True, exist_ok=True)
    while True:
        try:
            descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(descriptor)
            return lock
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise TimeoutError("capability telemetry lock timed out")
            time.sleep(0.03)


def append_capability_events(path: Path, events: Iterable[Mapping[str, Any]]) -> int:
    rows = [dict(event) for event in events]
    if not rows:
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = _lock(path)
    try:
        with path.open("a", encoding="utf-8", newline="\n") as handle:
            for event in rows:
                handle.write(json.dumps(event, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
    finally:
        try:
            lock.unlink()
        except FileNotFoundError:
            pass
    return len(rows)


def append_post_tool_use_event(path: Path, hook_input: Mapping[str, Any]) -> dict[str, Any]:
    if _clean_string(hook_input.get("hook_event_name")) not in {"", "PostToolUse"}:
        raise ValueError("expected a PostToolUse hook payload")
    session_id = _clean_string(hook_input.get("session_id"))
    turn_id = _clean_string(hook_input.get("turn_id"))
    tool_use_id = _clean_string(hook_input.get("tool_use_id"))
    tool_name = _clean_string(hook_input.get("tool_name"))
    if not tool_use_id or not tool_name:
        raise ValueError("tool_use_id and tool_name are required")
    provider, operation, layer = _split_tool_name(tool_name)
    event = _base_event(
        source_kind="live_post_tool_use",
        source_event_id=f"post-tool-use:{session_id}:{tool_use_id}",
        evidence_grade="live_exact_hook",
        layer=layer,
        session_id=session_id,
        turn_id=turn_id,
        agent_id=_clean_string(hook_input.get("agent_id")),
        agent_type=_clean_string(hook_input.get("agent_type")),
        model=_clean_string(hook_input.get("model")),
    )
    event.update(
        {
            "provider_name": provider,
            "operation_name": operation,
            "tool_name": tool_name,
            "tool_use_id": tool_use_id,
            "status": _normalized_status(None, hook_input.get("tool_response")),
            "input_sha256": _sha256_value(hook_input.get("tool_input")),
            "response_sha256": _sha256_value(hook_input.get("tool_response")),
            "cwd_sha256": _sha256_text(_clean_string(hook_input.get("cwd"))),
            "transcript_path_sha256": (
                _sha256_text(_clean_string(hook_input.get("transcript_path")))
                if _clean_string(hook_input.get("transcript_path"))
                else None
            ),
        }
    )
    append_capability_events(path, [event])
    return event


def _analytics_event(record: Mapping[str, Any], source_id: str) -> list[dict[str, Any]]:
    event_type = _clean_string(record.get("event_type"))
    params = _mapping(record.get("event_params"))
    session_id = _clean_string(_first(params, "session_id", "sessionId"))
    thread_id = _clean_string(_first(params, "thread_id", "threadId"))
    turn_id = _clean_string(_first(params, "turn_id", "turnId"))
    model = _clean_string(_first(params, "model_slug", "model", "modelSlug"))
    recorded_at = _clean_string(_first(record, "recorded_at", "timestamp", "created_at")) or None

    if event_type == "skill_invocation":
        event = _base_event(
            source_kind="codex_analytics_capture",
            source_event_id=source_id,
            evidence_grade="analytics_exact",
            layer="skill_invocation",
            recorded_at=recorded_at,
            session_id=session_id,
            thread_id=thread_id,
            turn_id=turn_id,
            model=model,
        )
        event.update(
            {
                "skill_name": _clean_string(_first(record, "skill_name", "skillName") or _first(params, "skill_name", "skillName")),
                "plugin_id": _clean_string(_first(params, "plugin_id", "pluginId")) or None,
                "invocation_type": _clean_string(_first(params, "invoke_type", "invocation_type", "invokeType")) or None,
                "status": "succeeded",
            }
        )
        return [event]

    if event_type == "codex_plugin_used":
        event = _base_event(
            source_kind="codex_analytics_capture",
            source_event_id=source_id,
            evidence_grade="analytics_exact",
            layer="plugin_use",
            recorded_at=recorded_at,
            session_id=session_id,
            thread_id=thread_id,
            turn_id=turn_id,
            model=model,
        )
        event.update(
            {
                "plugin_id": _clean_string(_first(params, "plugin_id", "pluginId")) or None,
                "plugin_name": _clean_string(_first(params, "plugin_name", "pluginName")) or None,
                "operation_name": "use",
                "status": "succeeded",
            }
        )
        return [event]

    if event_type == "codex_app_used":
        provider = _clean_string(_first(params, "app_name", "appName", "connector_id", "connectorId"))
        event = _base_event(
            source_kind="codex_analytics_capture",
            source_event_id=source_id,
            evidence_grade="analytics_exact",
            layer="connector_use",
            recorded_at=recorded_at,
            session_id=session_id,
            thread_id=thread_id,
            turn_id=turn_id,
            model=model,
        )
        event.update(
            {
                "provider_name": provider or None,
                "operation_name": "use",
                "invocation_type": _clean_string(_first(params, "invoke_type", "invocation_type", "invokeType")) or None,
                "status": "succeeded",
            }
        )
        return [event]

    if event_type in ANALYTICS_TOOL_EVENT_TYPES:
        explicit_layer = ANALYTICS_TOOL_EVENT_TYPES[event_type]
        tool_name = _clean_string(_first(params, "tool_name", "toolName", "name"))
        server = _clean_string(_first(params, "mcp_server_name", "mcpServerName", "server", "connector_id", "connectorId"))
        provider, operation, derived_layer = _split_tool_name(f"{server}.{tool_name}" if server and tool_name else tool_name or event_type)
        layer = explicit_layer
        if explicit_layer == "connector_tool":
            layer = derived_layer if derived_layer == "connector_tool" else explicit_layer
        event = _base_event(
            source_kind="codex_analytics_capture",
            source_event_id=source_id,
            evidence_grade="analytics_exact",
            layer=layer,
            recorded_at=recorded_at,
            session_id=session_id,
            thread_id=thread_id,
            turn_id=turn_id,
            model=model,
        )
        event.update(
            {
                "plugin_id": _clean_string(_first(params, "plugin_id", "pluginId")) or None,
                "provider_name": server or provider,
                "operation_name": tool_name or operation,
                "tool_name": f"{server}.{tool_name}" if server and tool_name else tool_name or event_type,
                "tool_use_id": _clean_string(_first(params, "item_id", "itemId", "tool_use_id", "toolUseId", "call_id", "callId")) or None,
                "status": _normalized_status(_first(params, "status", "terminal_status", "terminalStatus")),
            }
        )
        return [event]

    if event_type in {"codex_turn_event", "codex_turn"}:
        declared = {name: int(params.get(name) or 0) for name in SUMMARY_COUNT_FIELDS}
        event = _base_event(
            source_kind="codex_analytics_capture",
            source_event_id=source_id,
            evidence_grade="turn_summary_lower_bound",
            layer="turn_summary",
            recorded_at=recorded_at,
            session_id=session_id,
            thread_id=thread_id,
            turn_id=turn_id,
            model=model,
        )
        event.update({"declared_counts": declared, "status": _normalized_status(_first(params, "status"))})
        return [event]
    return []


def _rollout_call_event(
    payload: Mapping[str, Any],
    *,
    source_id: str,
    session_id: str | None,
    thread_id: str | None,
    turn_id: str | None,
    recorded_at: str | None,
) -> dict[str, Any] | None:
    item_type = _clean_string(_first(payload, "type", "item_type", "itemType")).casefold()
    accepted = {
        "function_call",
        "functioncall",
        "mcp_tool_call",
        "mcptoolcall",
        "custom_tool_call",
        "customtoolcall",
        "dynamic_tool_call",
        "dynamictoolcall",
        "web_search_call",
        "websearchcall",
        "computer_use_call",
        "computerusecall",
        "image_generation_call",
        "imagegenerationcall",
        "local_shell_call",
        "localshellcall",
    }
    if item_type not in accepted:
        return None
    tool_name = _clean_string(_first(payload, "name", "tool_name", "toolName", "tool"))
    server = _clean_string(_first(payload, "server", "mcp_server_name", "mcpServerName"))
    if server and tool_name and "." not in tool_name and not tool_name.startswith("mcp__"):
        qualified = f"{server}.{tool_name}"
    else:
        qualified = tool_name or item_type
    provider, operation, layer = _split_tool_name(qualified)
    if item_type in {"web_search_call", "websearchcall"}:
        layer = "web_search"
    elif item_type in {"computer_use_call", "computerusecall"}:
        layer = "computer_use"
    elif item_type in {"image_generation_call", "imagegenerationcall"}:
        layer = "image_generation"
    elif item_type in {"local_shell_call", "localshellcall"}:
        layer = "shell_tool"
    event = _base_event(
        source_kind="codex_rollout",
        source_event_id=source_id,
        evidence_grade="rollout_exact_call",
        layer=layer,
        recorded_at=recorded_at,
        session_id=session_id,
        thread_id=thread_id,
        turn_id=turn_id,
        model=_clean_string(_first(payload, "model", "model_slug", "modelSlug")),
    )
    call_id = _clean_string(_first(payload, "call_id", "callId", "id", "item_id", "itemId"))
    arguments = _first(payload, "arguments", "input", "tool_input", "toolInput")
    response = _first(payload, "output", "response", "tool_response", "toolResponse", "result")
    event.update(
        {
            "provider_name": provider or (server or None),
            "operation_name": operation,
            "tool_name": qualified,
            "tool_use_id": call_id or None,
            "status": _normalized_status(_first(payload, "status"), response),
            "input_sha256": _sha256_value(arguments) if arguments is not None else None,
            "response_sha256": _sha256_value(response) if response is not None else None,
        }
    )
    return event


def _walk_for_calls(
    value: Any,
    *,
    source_id: str,
    session_id: str | None,
    thread_id: str | None,
    turn_id: str | None,
    recorded_at: str | None,
    path: tuple[str, ...] = (),
) -> Iterator[dict[str, Any]]:
    if isinstance(value, Mapping):
        event = _rollout_call_event(
            value,
            source_id=source_id + ":" + "/".join(path or ("root",)),
            session_id=session_id,
            thread_id=thread_id,
            turn_id=turn_id,
            recorded_at=recorded_at,
        )
        if event is not None:
            yield event
            return
        for key, item in value.items():
            yield from _walk_for_calls(
                item,
                source_id=source_id,
                session_id=session_id,
                thread_id=thread_id,
                turn_id=turn_id,
                recorded_at=recorded_at,
                path=path + (str(key),),
            )
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _walk_for_calls(
                item,
                source_id=source_id,
                session_id=session_id,
                thread_id=thread_id,
                turn_id=turn_id,
                recorded_at=recorded_at,
                path=path + (str(index),),
            )


def normalize_history_record(
    record: Mapping[str, Any],
    *,
    source_id: str,
    session_id: str | None = None,
    source_path: Path | None = None,
    source_line: int | None = None,
) -> list[dict[str, Any]]:
    """Normalize one official analytics or rollout record into safe events."""

    analytics = _analytics_event(record, source_id)
    events = analytics if analytics else []
    if not analytics:
        payload = _mapping(record.get("payload"))
        derived_session = _clean_string(
            session_id
            or _first(record, "session_id", "sessionId")
            or _first(payload, "session_id", "sessionId")
        )
        thread_id = _clean_string(_first(record, "thread_id", "threadId") or _first(payload, "thread_id", "threadId"))
        turn_id = _clean_string(_first(record, "turn_id", "turnId") or _first(payload, "turn_id", "turnId"))
        recorded_at = _clean_string(_first(record, "timestamp", "recorded_at", "created_at")) or None
        direct = _rollout_call_event(
            payload if payload else record,
            source_id=source_id,
            session_id=derived_session,
            thread_id=thread_id,
            turn_id=turn_id,
            recorded_at=recorded_at,
        )
        if direct is not None:
            events = [direct]
        else:
            events = list(
                _walk_for_calls(
                    payload if payload else record,
                    source_id=source_id,
                    session_id=derived_session,
                    thread_id=thread_id,
                    turn_id=turn_id,
                    recorded_at=recorded_at,
                )
            )
    source_path_hash = _sha256_text(str(source_path.resolve())) if source_path else None
    for event in events:
        event["source_path_sha256"] = source_path_hash
        event["source_line"] = source_line
    return events


def load_capability_events(path: Path, *, limit: int = 200_000) -> list[dict[str, Any]]:
    if limit < 1 or limit > 2_000_000:
        raise ValueError("limit must be between 1 and 2000000")
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(value, dict):
                rows.append(value)
    return rows[-limit:]


def _semantic_key(event: Mapping[str, Any]) -> tuple[Any, ...]:
    layer = _clean_string(event.get("layer"))
    session_id = _clean_string(event.get("session_id"))
    turn_id = _clean_string(event.get("turn_id"))
    tool_use_id = _clean_string(event.get("tool_use_id"))
    if layer in TOOL_LAYERS and tool_use_id:
        return ("tool", session_id, turn_id, tool_use_id)
    if layer == "skill_invocation":
        return (
            "skill",
            session_id,
            turn_id,
            _clean_string(event.get("skill_name")),
            _clean_string(event.get("invocation_type")),
            _clean_string(event.get("plugin_id")),
        )
    if layer in {"plugin_use", "connector_use"}:
        return (
            layer,
            session_id,
            turn_id,
            _clean_string(event.get("plugin_id")),
            _clean_string(event.get("plugin_name")),
            _clean_string(event.get("provider_name")),
        )
    if layer == "turn_summary":
        return ("summary", session_id, _clean_string(event.get("thread_id")), turn_id)
    return ("source", _clean_string(event.get("source_event_id")))


def _routing_turns(path: Path | None) -> tuple[set[tuple[str, str]], set[tuple[str, str]], dict[str, int]]:
    if path is None or not path.exists():
        return set(), set(), {}
    selected: set[tuple[str, str]] = set()
    usage: set[tuple[str, str]] = set()
    selected_counts: dict[str, int] = {}
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(event, dict):
                continue
            key = (_clean_string(event.get("session_id")), _clean_string(event.get("turn_id")))
            if event.get("schema") == "starframe.skill-routing.event.v1" and event.get("selected"):
                selected.add(key)
                for item in event.get("selected") or []:
                    name = _clean_string(_mapping(item).get("name"))
                    if name:
                        selected_counts[name] = selected_counts.get(name, 0) + 1
            elif event.get("schema") == "starframe.skill-routing.usage.v1":
                usage.add(key)
    return selected, usage, selected_counts


def capability_analytics(path: Path, *, routing_path: Path | None = None) -> dict[str, Any]:
    raw_events = load_capability_events(path)
    unique: dict[tuple[Any, ...], dict[str, Any]] = {}
    duplicate_rows = 0
    for event in raw_events:
        key = _semantic_key(event)
        if key in unique:
            duplicate_rows += 1
            existing = unique[key]
            if existing.get("evidence_grade") != "live_exact_hook" and event.get("evidence_grade") == "live_exact_hook":
                unique[key] = event
            continue
        unique[key] = event
    events = list(unique.values())
    exact_events = [event for event in events if event.get("layer") != "turn_summary"]
    tool_events = [event for event in exact_events if event.get("layer") in TOOL_LAYERS]
    skill_events = [event for event in exact_events if event.get("layer") == "skill_invocation"]
    plugin_events = [event for event in exact_events if event.get("layer") == "plugin_use"]
    connector_use_events = [event for event in exact_events if event.get("layer") == "connector_use"]
    connector_tool_events = [event for event in tool_events if event.get("layer") == "connector_tool"]

    layer_counts: dict[str, int] = {}
    provider_counts: dict[str, int] = {}
    operation_counts: dict[str, int] = {}
    model_counts: dict[str, int] = {}
    status_counts: dict[str, int] = {}
    skill_counts: dict[str, int] = {}
    for event in exact_events:
        layer = _clean_string(event.get("layer")) or "unknown"
        layer_counts[layer] = layer_counts.get(layer, 0) + 1
        model = _clean_string(event.get("model")) or "unknown"
        model_counts[model] = model_counts.get(model, 0) + 1
        status = _clean_string(event.get("status")) or "unknown"
        status_counts[status] = status_counts.get(status, 0) + 1
        skill_name = _clean_string(event.get("skill_name"))
        if skill_name:
            skill_counts[skill_name] = skill_counts.get(skill_name, 0) + 1
    for event in tool_events:
        provider = _clean_string(event.get("provider_name")) or "builtin"
        operation = _clean_string(event.get("operation_name")) or _clean_string(event.get("tool_name")) or "unknown"
        provider_counts[provider] = provider_counts.get(provider, 0) + 1
        key = f"{provider}.{operation}"
        operation_counts[key] = operation_counts.get(key, 0) + 1

    exact_tools_by_turn: dict[tuple[str, str, str], int] = {}
    for event in tool_events:
        key = (
            _clean_string(event.get("session_id")),
            _clean_string(event.get("thread_id")),
            _clean_string(event.get("turn_id")),
        )
        exact_tools_by_turn[key] = exact_tools_by_turn.get(key, 0) + 1
    summary_gap = 0
    summaries = [event for event in events if event.get("layer") == "turn_summary"]
    for summary in summaries:
        key = (
            _clean_string(summary.get("session_id")),
            _clean_string(summary.get("thread_id")),
            _clean_string(summary.get("turn_id")),
        )
        declared = int(_mapping(summary.get("declared_counts")).get("total_tool_call_count") or 0)
        summary_gap += max(0, declared - exact_tools_by_turn.get(key, 0))

    selected_turns, usage_turns, selection_counts = _routing_turns(routing_path)
    invoked_turns = {
        (_clean_string(event.get("session_id")), _clean_string(event.get("turn_id")))
        for event in skill_events
    }
    skill_context_turns = selected_turns | invoked_turns
    tools_by_short_turn: dict[tuple[str, str], int] = {}
    for event in tool_events:
        key = (_clean_string(event.get("session_id")), _clean_string(event.get("turn_id")))
        tools_by_short_turn[key] = tools_by_short_turn.get(key, 0) + 1
    no_skill_turns = {key for key in tools_by_short_turn if key not in skill_context_turns}
    tool_calls_without_skills = sum(tools_by_short_turn[key] for key in no_skill_turns)
    tool_calls_with_skills = len(tool_events) - tool_calls_without_skills

    return {
        "schema": "starframe.capability.analytics.v1",
        "visibility": "USER_VISIBLE",
        "generated_at": utc_now(),
        "ledger_rows": len(raw_events),
        "deduplicated_rows": duplicate_rows,
        "capability_chain_events_exact": len(exact_events),
        "skill_invocations_exact": len(skill_events),
        "skill_selections_recorded": sum(selection_counts.values()),
        "skill_usage_receipt_turns": len(usage_turns),
        "plugin_uses_exact": len(plugin_events),
        "connector_uses_exact": len(connector_use_events),
        "connector_tool_calls_exact": len(connector_tool_events),
        "tool_calls_exact": len(tool_events),
        "summary_only_tool_calls_lower_bound": summary_gap,
        "tool_calls_lower_bound": len(tool_events) + summary_gap,
        "turns_with_tool_calls_but_no_skill_selection": len(no_skill_turns),
        "tool_calls_without_skill_selection": tool_calls_without_skills,
        "tool_calls_with_skill_selection": tool_calls_with_skills,
        "event_counts_by_layer": dict(sorted(layer_counts.items())),
        "skill_invocation_counts": dict(sorted(skill_counts.items(), key=lambda item: (-item[1], item[0]))),
        "skill_selection_counts": dict(sorted(selection_counts.items(), key=lambda item: (-item[1], item[0]))),
        "tool_calls_by_provider": dict(sorted(provider_counts.items(), key=lambda item: (-item[1], item[0]))),
        "tool_calls_by_operation": dict(sorted(operation_counts.items(), key=lambda item: (-item[1], item[0]))),
        "model_event_counts": dict(sorted(model_counts.items())),
        "status_counts": dict(sorted(status_counts.items())),
        "live_hook_events_exact": sum(1 for event in exact_events if event.get("source_kind") == "live_post_tool_use"),
        "historical_events_exact": sum(1 for event in exact_events if event.get("source_kind") in {"codex_analytics_capture", "codex_rollout"}),
        "last_event_at": max((_clean_string(event.get("recorded_at")) for event in events), default=None),
    }


def default_history_roots(plugin_root: Path, env: Mapping[str, str] | None = None) -> list[Path]:
    source = os.environ if env is None else env
    codex_home = Path(source.get("CODEX_HOME") or Path.home() / ".codex")
    roots = [
        codex_home / "analytics-events.jsonl",
        codex_home / "sessions",
        codex_home / "archived_sessions",
        codex_home / "logs",
    ]
    for raw in _clean_string(source.get("SKILL_ARBITER_HISTORY_ROOTS")).split(os.pathsep):
        if raw.strip():
            roots.append(Path(raw.strip()).expanduser())
    plugin_data = _clean_string(source.get("SKILL_ARBITER_PLUGIN_DATA"))
    if plugin_data:
        roots.append(Path(plugin_data) / "imports")
    return roots


def _history_files(roots: Sequence[Path], *, excluded: set[Path]) -> Iterator[Path]:
    allowed = {".jsonl", ".ndjson", ".json"}
    seen: set[Path] = set()
    for root in roots:
        if not root.exists():
            continue
        candidates = [root] if root.is_file() else root.rglob("*")
        for path in candidates:
            try:
                resolved = path.resolve()
            except OSError:
                continue
            if resolved in excluded or resolved in seen or not path.is_file() or path.suffix.casefold() not in allowed:
                continue
            seen.add(resolved)
            yield path


def _read_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"schema": "starframe.capability.backfill-state.v1", "files": {}}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"schema": "starframe.capability.backfill-state.v1", "files": {}}
    return value if isinstance(value, dict) else {"schema": "starframe.capability.backfill-state.v1", "files": {}}


def _write_state(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, sort_keys=True, indent=2), encoding="utf-8")
    os.replace(temporary, path)


def _records_from_file(path: Path, *, max_file_bytes: int) -> Iterator[tuple[int, Mapping[str, Any]]]:
    if path.stat().st_size > max_file_bytes:
        raise ValueError("history file exceeds configured size limit")
    if path.suffix.casefold() in {".jsonl", ".ndjson"}:
        with path.open("r", encoding="utf-8", errors="replace") as handle:
            for line_number, line in enumerate(handle, 1):
                if not line.strip():
                    continue
                value = json.loads(line)
                if isinstance(value, Mapping):
                    yield line_number, value
        return
    value = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    if isinstance(value, list):
        for index, item in enumerate(value, 1):
            if isinstance(item, Mapping):
                yield index, item
    elif isinstance(value, Mapping):
        events = value.get("events")
        if isinstance(events, list):
            for index, item in enumerate(events, 1):
                if isinstance(item, Mapping):
                    yield index, item
        else:
            yield 1, value


def backfill_capability_history(
    ledger_path: Path,
    roots: Sequence[Path],
    *,
    state_path: Path,
    max_file_bytes: int = 256 * 1024 * 1024,
) -> dict[str, Any]:
    """Incrementally import exact historical skill/plugin/tool evidence."""

    ledger_resolved = ledger_path.resolve()
    state_resolved = state_path.resolve()
    state = _read_state(state_path)
    file_state = state.setdefault("files", {})
    files_scanned = 0
    files_unchanged = 0
    records_scanned = 0
    errors: list[dict[str, str]] = []
    imported: list[dict[str, Any]] = []
    for path in _history_files(roots, excluded={ledger_resolved, state_resolved}):
        try:
            stat = path.stat()
            path_hash = _sha256_text(str(path.resolve()))
            fingerprint = f"{stat.st_size}:{stat.st_mtime_ns}"
            if _mapping(file_state.get(path_hash)).get("fingerprint") == fingerprint:
                files_unchanged += 1
                continue
            files_scanned += 1
            session_id: str | None = None
            for line_number, record in _records_from_file(path, max_file_bytes=max_file_bytes):
                records_scanned += 1
                record_type = _clean_string(record.get("type"))
                payload = _mapping(record.get("payload"))
                if record_type == "session_meta":
                    session_id = _clean_string(_first(payload, "id", "session_id", "sessionId")) or session_id
                record_hash = _sha256_value(record)
                source_id = f"history:{path_hash}:{line_number}:{record_hash}"
                imported.extend(
                    normalize_history_record(
                        record,
                        source_id=source_id,
                        session_id=session_id,
                        source_path=path,
                        source_line=line_number,
                    )
                )
            file_state[path_hash] = {
                "fingerprint": fingerprint,
                "size_bytes": stat.st_size,
                "mtime_ns": stat.st_mtime_ns,
                "scanned_at": utc_now(),
            }
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            errors.append({"path_sha256": _sha256_text(str(path)), "error": redact_text(f"{type(exc).__name__}: {exc}")[:500]})
    events_imported = append_capability_events(ledger_path, imported)
    state.update(
        {
            "schema": "starframe.capability.backfill-state.v1",
            "updated_at": utc_now(),
            "last_files_scanned": files_scanned,
            "last_events_imported": events_imported,
        }
    )
    _write_state(state_path, state)
    return {
        "schema": "starframe.capability.backfill-result.v1",
        "files_scanned": files_scanned,
        "files_unchanged": files_unchanged,
        "records_scanned": records_scanned,
        "events_imported": events_imported,
        "errors": errors,
        "analytics": capability_analytics(ledger_path),
    }
