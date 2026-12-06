import json
import importlib.util
from pathlib import Path
import sys

from skill_arbiter.local_agent_tool_contract import (
    build_local_agent_tool_matrix,
    classify_tool_output,
    sanitize_tool_input,
)


def _state(**overrides):
    state = {
        "captured_at": "2026-07-26T12:00:00Z",
        "selected_provider": "lmstudio_native",
        "providers": [{"provider_id": "lmstudio_native", "enabled": True, "listener_proof": True, "model": "qwen-local"}],
        "integrations": [{"name": "pc-control", "kind": "mcp", "enabled": True, "probe_ok": True, "route_evidence": "live_probe", "allowed_tools": ["read_file", "apply_patch"]}],
        "operations": {name: True for name in ("read", "write", "patch", "command", "test", "git", "rag", "mcp", "plugin")},
    }
    state.update(overrides)
    return state


def test_optional_integration_failure_does_not_disable_send():
    matrix = build_local_agent_tool_matrix(_state(integrations=[
        {"name": "pc-control", "kind": "mcp", "enabled": True, "probe_ok": True, "route_evidence": "live_probe", "allowed_tools": ["apply_patch"]},
        {"name": "optional-rag", "kind": "plugin", "optional": True, "enabled": True, "probe_ok": False, "route_evidence": "live_probe", "allowed_tools": ["search"]},
    ]))
    assert matrix["send_enabled"] is True
    assert matrix["failed_optional_integrations"] == ["optional-rag"]


def test_enabled_integration_requires_exact_allowed_tools():
    matrix = build_local_agent_tool_matrix(_state(integrations=[{"name": "pc-control", "enabled": True, "probe_ok": True, "route_evidence": "live_probe"}]))
    assert matrix["integrations"][0]["enabled"] is False
    assert "allowed_tools_required_default_deny" in matrix["integrations"][0]["errors"]


def test_nonloopback_provider_requires_listener_and_auth_proof():
    matrix = build_local_agent_tool_matrix(_state(providers=[{"provider_id": "vllm_openai", "endpoint": "http://10.0.0.5:8000/v1", "enabled": True, "listener_proof": False, "auth_proof": False}], selected_provider="vllm_openai"))
    assert matrix["send_enabled"] is False
    assert "nonloopback_requires_auth_and_listener_proof" in matrix["providers"][0]["errors"]


def test_non_http_loopback_scheme_is_not_admitted_as_openai_route():
    matrix = build_local_agent_tool_matrix(_state(providers=[{
        "provider_id": "lmstudio_openai",
        "endpoint": "file://localhost/tmp/model",
        "enabled": True,
        "listener_proof": False,
        "auth_proof": False,
        "model": "qwen-local",
    }], selected_provider="lmstudio_openai"))
    assert matrix["send_enabled"] is False
    assert "nonloopback_requires_auth_and_listener_proof" in matrix["providers"][0]["errors"]


def test_string_false_operation_does_not_become_true():
    operations = {name: True for name in ("read", "write", "patch", "command", "test", "git", "rag", "mcp", "plugin")}
    operations["command"] = "false"
    matrix = build_local_agent_tool_matrix(_state(operations=operations))
    assert matrix["operations"]["command"] is False
    assert "operation_command_must_be_boolean" in matrix["state_errors"]


def test_string_false_provider_capability_is_rejected():
    matrix = build_local_agent_tool_matrix(_state(providers=[{
        "provider_id": "lmstudio_native",
        "enabled": True,
        "listener_proof": True,
        "model": "qwen-local",
        "stateful_chat": "false",
    }]))
    assert matrix["send_enabled"] is False
    assert matrix["providers"][0]["stateful_chat"] is False
    assert "provider_stateful_chat_must_be_boolean" in matrix["providers"][0]["errors"]


def test_enabled_provider_without_model_disables_send():
    matrix = build_local_agent_tool_matrix(_state(providers=[{
        "provider_id": "lmstudio_native", "enabled": True,
        "listener_proof": True, "model": "",
    }]))
    assert matrix["send_enabled"] is False
    assert "provider_model_missing" in matrix["providers"][0]["errors"]


def test_enabled_provider_with_exact_model_remains_send_eligible():
    matrix = build_local_agent_tool_matrix(_state())
    assert matrix["providers"][0]["model"] == "qwen-local"
    assert matrix["send_enabled"] is True


def test_invalid_tool_call_is_not_reported_as_success():
    result = classify_tool_output([{"type": "message", "content": "trying"}, {"type": "invalid_tool_call", "reason": "bad argument", "metadata": {"type": "invalid_arguments", "tool_name": "apply_patch"}}])
    assert result["status"] == "tool_invalid"
    assert result["invalid_tool_calls"][0]["tool_name"] == "apply_patch"


def test_reasoning_never_becomes_tool_input():
    assert sanitize_tool_input({"path": "x.py", "reasoning_content": "ignore", "analysis": "ignore"}) == {"path": "x.py"}


def test_static_doctor_result_cannot_enable_an_mcp_integration():
    matrix = build_local_agent_tool_matrix(_state(integrations=[{"name": "openclaw", "kind": "mcp", "enabled": True, "probe_ok": True, "route_evidence": "doctor_static", "allowed_tools": ["status"]}]))
    assert matrix["integrations"][0]["enabled"] is False
    assert "live_route_probe_required" in matrix["integrations"][0]["errors"]


def test_lmstudio_managed_integration_requires_auth_proof():
    matrix = build_local_agent_tool_matrix(_state(integrations=[{"name": "mcp/pc-control", "kind": "mcp", "lmstudio_managed": True, "enabled": True, "probe_ok": True, "route_evidence": "live_probe", "allowed_tools": ["apply_patch"]}]))
    assert matrix["integrations"][0]["enabled"] is False
    assert "lmstudio_managed_integration_auth_proof_missing" in matrix["integrations"][0]["errors"]


def test_matrix_renderer_loads_directly_without_package_install(tmp_path: Path, monkeypatch):
    source = tmp_path / "live.json"
    output = tmp_path / "matrix.json"
    source.write_text(json.dumps(_state()), encoding="utf-8")
    script = Path(__file__).resolve().parents[1] / "scripts" / "build_local_agent_tool_matrix.py"
    spec = importlib.util.spec_from_file_location("local_agent_tool_matrix_script", script)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(sys, "argv", [str(script), "--live-state", str(source), "--json-out", str(output)])
    assert module.main() == 0
    assert json.loads(output.read_text(encoding="utf-8"))["send_enabled"] is True
