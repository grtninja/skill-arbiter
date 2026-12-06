"""First-party admission contract for tool-enabled local agents.

The contract deliberately distinguishes a healthy model send path from optional
tool integrations.  A broken optional MCP/plugin must be reported as failed
without disabling a valid local-model request.  Tool access is default-deny and
is granted only by the exact per-job ``allowed_tools`` list.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from urllib.parse import urlparse
from typing import Any


SCHEMA = "starframe.local_agent_tool_contract.v1"
REQUIRED_OPERATION_CLASSES = (
    "read",
    "write",
    "patch",
    "command",
    "test",
    "git",
    "rag",
    "mcp",
    "plugin",
)
LIVE_ROUTE_EVIDENCE = "live_probe"

PROVIDER_DEFAULTS: dict[str, dict[str, Any]] = {
    "lmstudio_native": {
        "endpoint_family": "lmstudio_api_v1_chat",
        "endpoint": "http://127.0.0.1:1234/api/v1/chat",
        "stateful_chat": True,
        "responses": False,
        "structured_output": True,
        "tool_parser": "lmstudio_native",
        "reasoning_field": "reasoning_content_internal_only",
    },
    "lmstudio_openai": {
        "endpoint_family": "openai_compatible",
        "endpoint": "http://127.0.0.1:1234/v1",
        "stateful_chat": False,
        "responses": True,
        "structured_output": True,
        "tool_parser": "openai_compatible",
        "reasoning_field": "reasoning_content_internal_only",
    },
    "vllm_openai": {
        "endpoint_family": "openai_compatible",
        "endpoint": "http://127.0.0.1:8000/v1",
        "stateful_chat": False,
        "responses": True,
        "structured_output": True,
        "tool_parser": "hermes_required_for_qwen",
        "reasoning_field": "reasoning_content_internal_only",
    },
}


def _loopback(url: str) -> bool:
    parsed = urlparse(url)
    return (
        parsed.scheme.lower() in {"http", "https"}
        and parsed.hostname in {"127.0.0.1", "localhost", "::1"}
    )


def _strict_bool(
    raw: Mapping[str, Any],
    key: str,
    *,
    default: bool,
    errors: list[str],
    prefix: str,
) -> bool:
    if key not in raw:
        return default
    value = raw.get(key)
    if type(value) is not bool:
        errors.append(f"{prefix}_{key}_must_be_boolean")
        return False
    return value


def _clean_tools(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return sorted({str(item).strip() for item in value if str(item).strip()})


def sanitize_tool_input(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Remove model reasoning from a tool argument payload.

    Qwen/vLLM reasoning is diagnostics, never an argument source for an MCP,
    plugin, command, patch, or Git tool invocation.
    """

    return {
        str(key): value
        for key, value in payload.items()
        if str(key) not in {"reasoning", "reasoning_content", "analysis"}
    }


def classify_tool_output(output: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Classify native LM Studio output without turning invalid calls into success."""

    tool_calls = 0
    invalid_calls: list[dict[str, str]] = []
    messages = 0
    for item in output:
        item_type = str(item.get("type") or "")
        if item_type == "tool_call":
            tool_calls += 1
        elif item_type == "invalid_tool_call":
            metadata = item.get("metadata") if isinstance(item.get("metadata"), Mapping) else {}
            invalid_calls.append(
                {
                    "tool_name": str(metadata.get("tool_name") or item.get("tool_name") or ""),
                    "reason": str(item.get("reason") or "invalid_tool_call"),
                    "kind": str(metadata.get("type") or "invalid_arguments"),
                }
            )
        elif item_type == "message":
            messages += 1
    return {
        "tool_calls": tool_calls,
        "invalid_tool_calls": invalid_calls,
        "messages": messages,
        "status": "tool_invalid" if invalid_calls else "ok",
    }


def _provider_row(raw: Mapping[str, Any]) -> dict[str, Any]:
    provider_id = str(raw.get("provider_id") or "").strip()
    defaults = PROVIDER_DEFAULTS.get(provider_id, {})
    endpoint = str(raw.get("endpoint") or defaults.get("endpoint") or "").strip()
    enabled = raw.get("enabled") is True
    listener_proof = raw.get("listener_proof") is True
    auth_proof = raw.get("auth_proof") is True
    errors: list[str] = []
    if provider_id not in PROVIDER_DEFAULTS:
        errors.append("provider_descriptor_unknown")
    if not endpoint:
        errors.append("endpoint_missing")
    elif not _loopback(endpoint) and not (listener_proof and auth_proof):
        errors.append("nonloopback_requires_auth_and_listener_proof")
    if enabled and not listener_proof:
        errors.append("enabled_provider_listener_proof_missing")
    model = str(raw.get("model") or "").strip()
    if enabled and not model:
        errors.append("provider_model_missing")
    stateful_chat = _strict_bool(
        raw,
        "stateful_chat",
        default=bool(defaults.get("stateful_chat", False)),
        errors=errors,
        prefix="provider",
    )
    responses = _strict_bool(
        raw,
        "responses",
        default=bool(defaults.get("responses", False)),
        errors=errors,
        prefix="provider",
    )
    structured_output = _strict_bool(
        raw,
        "structured_output",
        default=bool(defaults.get("structured_output", False)),
        errors=errors,
        prefix="provider",
    )
    return {
        "provider_id": provider_id,
        "endpoint": endpoint,
        "endpoint_family": str(raw.get("endpoint_family") or defaults.get("endpoint_family") or ""),
        "model": model,
        "stateful_chat": stateful_chat,
        "responses": responses,
        "structured_output": structured_output,
        "tool_parser": str(raw.get("tool_parser") or defaults.get("tool_parser") or ""),
        "reasoning_field": str(raw.get("reasoning_field") or defaults.get("reasoning_field") or ""),
        "enabled": enabled and not errors,
        "errors": errors,
    }


def build_local_agent_tool_matrix(live_state: Mapping[str, Any]) -> dict[str, Any]:
    """Build an enabled/failed matrix from a PC Control live-state snapshot.

    Required state fields are intentionally small: a capture time, provider
    descriptors, and integration descriptors.  Optional integrations are
    independently failed; they cannot make ``send_enabled`` false when a
    selected provider is healthy.
    """

    state_errors: list[str] = []
    if not str(live_state.get("captured_at") or "").strip():
        state_errors.append("captured_at_missing")
    raw_providers = live_state.get("providers")
    if not isinstance(raw_providers, list):
        raw_providers = []
        state_errors.append("providers_missing")
    providers = [_provider_row(item) for item in raw_providers if isinstance(item, Mapping)]
    selected_provider = str(live_state.get("selected_provider") or "").strip()
    selected = next((row for row in providers if row["provider_id"] == selected_provider), None)
    if selected is None:
        state_errors.append("selected_provider_missing")
    elif not selected["enabled"]:
        state_errors.append("selected_provider_not_healthy")

    raw_integrations = live_state.get("integrations")
    if not isinstance(raw_integrations, list):
        raw_integrations = []
        state_errors.append("integrations_missing")
    integrations: list[dict[str, Any]] = []
    for raw in raw_integrations:
        if not isinstance(raw, Mapping):
            continue
        name = str(raw.get("name") or "").strip()
        optional = raw.get("optional") is True
        allowed_tools = _clean_tools(raw.get("allowed_tools"))
        route_evidence = str(raw.get("route_evidence") or "").strip()
        integration_errors: list[str] = []
        if not name:
            integration_errors.append("integration_name_missing")
        if raw.get("enabled") is True and not allowed_tools:
            integration_errors.append("allowed_tools_required_default_deny")
        if raw.get("enabled") is True and raw.get("probe_ok") is not True:
            integration_errors.append("integration_probe_failed")
        if raw.get("enabled") is True and route_evidence != LIVE_ROUTE_EVIDENCE:
            integration_errors.append("live_route_probe_required")
        if raw.get("lmstudio_managed") is True and raw.get("auth_proof") is not True:
            integration_errors.append("lmstudio_managed_integration_auth_proof_missing")
        integrations.append(
            {
                "name": name,
                "kind": str(raw.get("kind") or "mcp"),
                "optional": optional,
                "route_evidence": route_evidence,
                "allowed_tools": allowed_tools,
                "enabled": raw.get("enabled") is True and not integration_errors,
                "failed": bool(integration_errors),
                "errors": integration_errors,
            }
        )

    operations = live_state.get("operations") if isinstance(live_state.get("operations"), Mapping) else {}
    operation_rows: dict[str, bool] = {}
    for operation in REQUIRED_OPERATION_CLASSES:
        raw_value = operations.get(operation)
        if type(raw_value) is not bool:
            operation_rows[operation] = False
            if operation in operations:
                state_errors.append(f"operation_{operation}_must_be_boolean")
            continue
        operation_rows[operation] = raw_value
    return {
        "schema": SCHEMA,
        "captured_at": str(live_state.get("captured_at") or ""),
        "selected_provider": selected_provider,
        "providers": providers,
        "integrations": integrations,
        "operations": operation_rows,
        "send_enabled": bool(selected and selected["enabled"]),
        "failed_optional_integrations": [row["name"] for row in integrations if row["optional"] and row["failed"]],
        "state_errors": state_errors,
        "contract_rules": {
            "default_tool_access": "deny",
            "allowed_tools": "exact_per_job",
            "invalid_tool_call": "failed_not_generic_success",
            "reasoning_content": "internal_only_not_tool_input",
            "optional_integration_failure": "isolated_from_send_and_healthy_integrations",
            "mcp_doctor": "static_evidence_only",
            "enabled_mcp_or_plugin": "live_route_probe_required",
            "lmstudio_managed_mcp": "auth_proof_required",
        },
    }
