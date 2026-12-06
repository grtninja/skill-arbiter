"""Dependency-free stdio MCP server for historical skill-census receipts."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable
import json
import os
import sys

PLUGIN_ROOT = Path(
    os.environ.get("SKILL_ARBITER_PLUGIN_ROOT")
    or Path(__file__).resolve().parents[1]
).resolve()
PLUGIN_DATA = Path(
    os.environ.get("SKILL_ARBITER_PLUGIN_DATA") or PLUGIN_ROOT / ".runtime"
).resolve()
sys.path.insert(0, str(PLUGIN_ROOT))

from skill_arbiter.skill_census import (  # noqa: E402
    import_skill_census_receipt,
    skill_census_analytics,
    validate_skill_census_receipt,
)

CENSUS_PATH = PLUGIN_DATA / "skill-census-events.jsonl"
READ_ONLY = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
}
IDEMPOTENT_LOCAL_WRITE = {
    "readOnlyHint": False,
    "destructiveHint": False,
    "idempotentHint": True,
}


def _receipt(arguments: dict[str, Any]) -> dict[str, Any]:
    value = arguments.get("receipt")
    if not isinstance(value, dict):
        raise ValueError("receipt must be a JSON object")
    return value


def _validate(arguments: dict[str, Any]) -> dict[str, Any]:
    return validate_skill_census_receipt(_receipt(arguments))


def _import(arguments: dict[str, Any]) -> dict[str, Any]:
    return import_skill_census_receipt(CENSUS_PATH, _receipt(arguments))


def _analytics(arguments: dict[str, Any]) -> dict[str, Any]:
    del arguments
    return skill_census_analytics(CENSUS_PATH)


TOOLS: dict[
    str,
    tuple[
        str,
        dict[str, Any],
        dict[str, bool],
        Callable[[dict[str, Any]], dict[str, Any]],
    ],
] = {
    "skill_census_validate_receipt": (
        "Validate a machine-generated skill census, including frequency-map checksums, without persisting it.",
        {
            "type": "object",
            "properties": {"receipt": {"type": "object"}},
            "required": ["receipt"],
            "additionalProperties": False,
        },
        READ_ONLY,
        _validate,
    ),
    "skill_census_import_receipt": (
        "Idempotently preserve unique machine-generated skill-census evidence; regenerated receipt identities do not create duplicate ledger rows.",
        {
            "type": "object",
            "properties": {"receipt": {"type": "object"}},
            "required": ["receipt"],
            "additionalProperties": False,
        },
        IDEMPOTENT_LOCAL_WRITE,
        _import,
    ),
    "skill_census_analytics": (
        "Report non-overlapping corroborated SKILL.md execution counts, coverage conflicts, unresolved labels, and first-class invocation evidence status.",
        {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        READ_ONLY,
        _analytics,
    ),
}


def tool_list() -> list[dict[str, Any]]:
    return [
        {
            "name": name,
            "description": description,
            "inputSchema": schema,
            "annotations": annotations,
        }
        for name, (description, schema, annotations, _) in TOOLS.items()
    ]


def handle_message(message: dict[str, Any]) -> dict[str, Any] | None:
    request_id = message.get("id")
    method = message.get("method")
    if request_id is None:
        return None
    if method == "initialize":
        requested = str((message.get("params") or {}).get("protocolVersion") or "")
        supported = {
            "2024-11-05",
            "2025-03-26",
            "2025-06-18",
            "2025-11-25",
            "2026-07-28",
        }
        version = requested if requested in supported else "2025-11-25"
        result = {
            "protocolVersion": version,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {
                "name": "skill-arbiter-census",
                "version": "0.2.46",
            },
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": tool_list()}
    elif method == "tools/call":
        params = message.get("params") or {}
        name = str(params.get("name") or "")
        arguments = params.get("arguments") or {}
        try:
            handler = TOOLS[name][3]
            value = handler(dict(arguments))
            result = {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(value, sort_keys=True),
                    }
                ],
                "structuredContent": value,
                "isError": False,
            }
        except Exception as exc:
            result = {
                "content": [
                    {
                        "type": "text",
                        "text": f"{type(exc).__name__}: invalid skill census input",
                    }
                ],
                "isError": True,
            }
    else:
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32601, "message": f"method not found: {method}"},
        }
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def main() -> int:
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            response = handle_message(json.loads(line))
            if response is not None:
                sys.stdout.write(
                    json.dumps(response, sort_keys=True, separators=(",", ":"))
                    + "\n"
                )
                sys.stdout.flush()
        except Exception as exc:
            sys.stderr.write(f"skill-census-mcp: {type(exc).__name__}\n")
            sys.stderr.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
