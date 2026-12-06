"""Historical adapters for Codex analytics, Codex rollouts, and ChatGPT exports.

The normalized ledger stays source-neutral in :mod:`capability_ledger`. This
module expands batched analytics payloads and transcript-specific tool-call
shapes before handing each exact event to that ledger.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterator, Mapping, Sequence
import json
import os

from . import capability_ledger as ledger


def _chatgpt_recipient_event(record: Mapping[str, Any], source_id: str) -> dict[str, Any] | None:
    role = ledger._clean_string(record.get("role")).casefold()
    recipient = ledger._clean_string(
        record.get("recipient")
        or record.get("to")
        or record.get("tool_name")
        or record.get("toolName")
    )
    if role not in {"assistant", "model"} or not recipient or "." not in recipient:
        return None
    provider, operation, layer = ledger._split_tool_name(recipient)
    session_id = ledger._clean_string(record.get("session_id") or record.get("sessionId"))
    turn_id = ledger._clean_string(record.get("turn_id") or record.get("turnId"))
    tool_use_id = ledger._clean_string(record.get("tool_use_id") or record.get("toolUseId") or record.get("id"))
    event = ledger._base_event(
        source_kind="chatgpt_transcript",
        source_event_id=source_id,
        evidence_grade="transcript_exact_call",
        layer=layer,
        recorded_at=ledger._clean_string(record.get("timestamp") or record.get("recorded_at")) or None,
        session_id=session_id,
        thread_id=ledger._clean_string(record.get("thread_id") or record.get("threadId")),
        turn_id=turn_id,
        agent_id=ledger._clean_string(record.get("agent_id") or record.get("agentId")),
        model=ledger._clean_string(record.get("model")),
    )
    event.update(
        {
            "provider_name": provider,
            "operation_name": operation,
            "tool_name": recipient,
            "tool_use_id": tool_use_id or None,
            "status": "called",
            "input_sha256": ledger._sha256_value(record.get("content")),
        }
    )
    return event


def _chatgpt_tool_call_events(record: Mapping[str, Any], source_id: str) -> list[dict[str, Any]]:
    calls = record.get("tool_calls") or record.get("toolCalls")
    if not isinstance(calls, list):
        return []
    events: list[dict[str, Any]] = []
    for index, value in enumerate(calls):
        if not isinstance(value, Mapping):
            continue
        function = value.get("function")
        function_map = function if isinstance(function, Mapping) else value
        name = ledger._clean_string(
            function_map.get("name")
            or value.get("name")
            or value.get("tool_name")
            or value.get("toolName")
        )
        if not name:
            continue
        provider, operation, layer = ledger._split_tool_name(name)
        event = ledger._base_event(
            source_kind="chatgpt_transcript",
            source_event_id=f"{source_id}:tool-call:{index}",
            evidence_grade="transcript_exact_call",
            layer=layer,
            recorded_at=ledger._clean_string(record.get("timestamp") or record.get("recorded_at")) or None,
            session_id=ledger._clean_string(record.get("session_id") or record.get("sessionId")),
            thread_id=ledger._clean_string(record.get("thread_id") or record.get("threadId")),
            turn_id=ledger._clean_string(record.get("turn_id") or record.get("turnId")),
            agent_id=ledger._clean_string(record.get("agent_id") or record.get("agentId")),
            model=ledger._clean_string(record.get("model")),
        )
        event.update(
            {
                "provider_name": provider,
                "operation_name": operation,
                "tool_name": name,
                "tool_use_id": ledger._clean_string(value.get("id") or value.get("call_id") or value.get("callId")) or None,
                "status": "called",
                "input_sha256": ledger._sha256_value(function_map.get("arguments")),
            }
        )
        events.append(event)
    return events


def normalize_history_record(
    record: Mapping[str, Any],
    *,
    source_id: str,
    session_id: str | None = None,
    source_path: Path | None = None,
    source_line: int | None = None,
) -> list[dict[str, Any]]:
    """Normalize one record, including batched and ChatGPT transcript shapes."""

    batched = record.get("events")
    if isinstance(batched, list):
        events: list[dict[str, Any]] = []
        for index, item in enumerate(batched):
            if isinstance(item, Mapping):
                events.extend(
                    normalize_history_record(
                        item,
                        source_id=f"{source_id}:event:{index}",
                        session_id=session_id,
                        source_path=source_path,
                        source_line=source_line,
                    )
                )
        return events

    recipient = _chatgpt_recipient_event(record, source_id)
    if recipient is not None:
        events = [recipient]
    else:
        tool_calls = _chatgpt_tool_call_events(record, source_id)
        events = tool_calls or ledger.normalize_history_record(
            record,
            source_id=source_id,
            session_id=session_id,
            source_path=source_path,
            source_line=source_line,
        )

    source_path_hash = ledger._sha256_text(str(source_path.resolve())) if source_path else None
    for event in events:
        event["source_path_sha256"] = source_path_hash
        event["source_line"] = source_line
        if event.get("source_kind") == "codex_analytics_capture" and event.get("layer") == "connector_tool":
            # Current Codex analytics calls this field mcp_tool_name. Older
            # captures and tests used tool_name. Preserve either shape.
            params = record.get("event_params")
            if isinstance(params, Mapping):
                mcp_tool_name = ledger._clean_string(params.get("mcp_tool_name") or params.get("mcpToolName"))
                server = ledger._clean_string(params.get("mcp_server_name") or params.get("mcpServerName"))
                if mcp_tool_name:
                    event["operation_name"] = mcp_tool_name
                    event["tool_name"] = f"{server}.{mcp_tool_name}" if server else mcp_tool_name
                    event["provider_name"] = server or event.get("provider_name")
    return events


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
        yield 1, value


def backfill_capability_history(
    ledger_path: Path,
    roots: Sequence[Path],
    *,
    state_path: Path,
    max_file_bytes: int = 256 * 1024 * 1024,
) -> dict[str, Any]:
    """Incrementally import exact Codex and ChatGPT capability evidence."""

    ledger_resolved = ledger_path.resolve()
    state_resolved = state_path.resolve()
    state = ledger._read_state(state_path)
    file_state = state.setdefault("files", {})
    files_scanned = 0
    files_unchanged = 0
    records_scanned = 0
    errors: list[dict[str, str]] = []
    imported: list[dict[str, Any]] = []
    for path in ledger._history_files(roots, excluded={ledger_resolved, state_resolved}):
        try:
            stat = path.stat()
            path_hash = ledger._sha256_text(str(path.resolve()))
            fingerprint = f"{stat.st_size}:{stat.st_mtime_ns}"
            if ledger._mapping(file_state.get(path_hash)).get("fingerprint") == fingerprint:
                files_unchanged += 1
                continue
            files_scanned += 1
            session_id: str | None = None
            for line_number, record in _records_from_file(path, max_file_bytes=max_file_bytes):
                records_scanned += 1
                record_type = ledger._clean_string(record.get("type"))
                payload = ledger._mapping(record.get("payload"))
                if record_type == "session_meta":
                    session_id = ledger._clean_string(
                        ledger._first(payload, "id", "session_id", "sessionId")
                    ) or session_id
                record_hash = ledger._sha256_value(record)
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
                "scanned_at": ledger.utc_now(),
            }
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            errors.append(
                {
                    "path_sha256": ledger._sha256_text(str(path)),
                    "error": ledger.redact_text(f"{type(exc).__name__}: {exc}")[:500],
                }
            )
    events_imported = ledger.append_capability_events(ledger_path, imported)
    state.update(
        {
            "schema": "starframe.capability.backfill-state.v1",
            "updated_at": ledger.utc_now(),
            "last_files_scanned": files_scanned,
            "last_events_imported": events_imported,
        }
    )
    ledger._write_state(state_path, state)
    return {
        "schema": "starframe.capability.backfill-result.v1",
        "files_scanned": files_scanned,
        "files_unchanged": files_unchanged,
        "records_scanned": records_scanned,
        "events_imported": events_imported,
        "errors": errors,
        "analytics": ledger.capability_analytics(ledger_path),
    }


def default_history_roots(plugin_root: Path, env: Mapping[str, str] | None = None) -> list[Path]:
    return ledger.default_history_roots(plugin_root, env)
