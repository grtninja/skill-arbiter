from __future__ import annotations

from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
from unittest import mock

import pytest

from scripts import nullclaw_agent
from skill_arbiter import agent_server


@pytest.fixture(autouse=True)
def _trusted_test_lease_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(nullclaw_agent, "TRUSTED_LEASE_ROOT", tmp_path.resolve())


def _lease(expires_at: str, lease_path: Path) -> dict[str, object]:
    identity = nullclaw_agent.capture_current_process_identity()
    launch_spec = {
        "host": "127.0.0.1",
        "port": 17665,
        "lease_path": str(lease_path),
        "command": ["python", "scripts/nullclaw_agent.py"],
    }
    launch_spec_sha256 = nullclaw_agent.sha256_json(launch_spec)
    return {
        "schema_version": 1,
        "lease_id": "lease-1",
        "owner_task_id": "task-1",
        "owner_id": "task-1",
        "task_or_lease_id": "lease-1",
        "pid": identity["pid"],
        "process_create_time": identity["process_create_time"],
        "executable_path": identity["executable_path"],
        "executable_sha256": identity["executable_sha256"],
        "process_command_sha256": identity["process_command_sha256"],
        "repo_script_identity": {
            "script_path": identity["script_path"],
            "script_sha256": identity["script_sha256"],
        },
        "host": "127.0.0.1",
        "port": 17665,
        "lease_path": str(lease_path),
        "launch_spec": launch_spec,
        "launch_spec_sha256": launch_spec_sha256,
        "command_or_executable_fingerprint": launch_spec_sha256,
        "lifetime_class": "resident_detached",
        "expected_terminal_event": "child-terminal",
        "lease_expires_at": expires_at,
        "state": "running",
    }


def _gate(lease_path: Path, *, max_lifetime_seconds: float = 3600.0):
    return nullclaw_agent.ChildLifetimeGate(
        lease_path=lease_path,
        max_lifetime_seconds=max_lifetime_seconds,
        expected_host="127.0.0.1",
        expected_port=17665,
    )


def test_child_lifetime_gate_stops_at_hard_shelf_life() -> None:
    gate = nullclaw_agent.ChildLifetimeGate(
        lease_path=None,
        max_lifetime_seconds=60.0,
    )
    gate.started_monotonic = 0.0
    with mock.patch.object(nullclaw_agent.time, "monotonic", return_value=61.0):
        assert gate() is False
    assert gate.stop_reason == "maximum_shelf_life_expired"


def test_child_lifetime_gate_stops_when_lease_is_missing_after_grace(tmp_path: Path) -> None:
    gate = nullclaw_agent.ChildLifetimeGate(
        lease_path=tmp_path / "missing.json",
        max_lifetime_seconds=3600.0,
        startup_grace_seconds=5.0,
    )
    gate.started_monotonic = 0.0
    with mock.patch.object(nullclaw_agent.time, "monotonic", return_value=6.0):
        assert gate() is False
    assert gate.stop_reason == "lease_unavailable_after_startup_grace"


def test_child_lifetime_gate_accepts_future_exact_owner_lease(tmp_path: Path) -> None:
    lease_path = tmp_path / "lease.json"
    expiry = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
    lease_path.write_text(json.dumps(_lease(expiry, lease_path)), encoding="utf-8")
    gate = _gate(lease_path)

    assert gate() is True
    assert gate.stop_reason == ""
    assert gate.bound_lease_id == "lease-1"
    assert gate.bound_owner_id == "task-1"


def test_child_lifetime_gate_rotates_shelf_when_exact_lease_is_renewed(tmp_path: Path) -> None:
    lease_path = tmp_path / "lease.json"
    expiry = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
    lease_path.write_text(json.dumps(_lease(expiry, lease_path)), encoding="utf-8")
    gate = _gate(lease_path, max_lifetime_seconds=60.0)
    gate.started_monotonic = 0.0

    with mock.patch.object(nullclaw_agent.time, "monotonic", side_effect=[61.0, 61.0]):
        assert gate() is True

    assert gate.stop_reason == ""
    assert gate.shelf_rotation_count == 1
    assert gate.started_monotonic == 61.0


def test_child_lifetime_gate_stops_on_expired_renewable_lease(tmp_path: Path) -> None:
    lease_path = tmp_path / "lease.json"
    expiry = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
    lease_path.write_text(json.dumps(_lease(expiry, lease_path)), encoding="utf-8")
    gate = _gate(lease_path)

    assert gate() is False
    assert gate.stop_reason == "renewable_lease_expired"


def test_child_lifetime_gate_rejects_pid_reuse_creation_time_mismatch(tmp_path: Path) -> None:
    lease_path = tmp_path / "lease.json"
    expiry = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
    lease = _lease(expiry, lease_path)
    lease["process_create_time"] = float(lease["process_create_time"]) - 100.0
    lease_path.write_text(json.dumps(lease), encoding="utf-8")
    gate = _gate(lease_path)

    assert gate() is False
    assert gate.stop_reason == "lease_identity_mismatch:creation_time_mismatch"


def test_child_lifetime_gate_rejects_lease_replacement_after_binding(tmp_path: Path) -> None:
    lease_path = tmp_path / "lease.json"
    expiry = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
    lease = _lease(expiry, lease_path)
    lease_path.write_text(json.dumps(lease), encoding="utf-8")
    gate = _gate(lease_path)
    assert gate() is True

    lease["lease_id"] = "lease-2"
    lease["task_or_lease_id"] = "lease-2"
    lease_path.write_text(json.dumps(lease), encoding="utf-8")
    assert gate() is False
    assert gate.stop_reason == "lease_replaced"


def test_child_lifetime_gate_rejects_owner_change_without_handoff(tmp_path: Path) -> None:
    lease_path = tmp_path / "lease.json"
    expiry = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
    lease = _lease(expiry, lease_path)
    lease_path.write_text(json.dumps(lease), encoding="utf-8")
    gate = _gate(lease_path)
    assert gate() is True

    lease["owner_id"] = "task-2"
    lease["owner_task_id"] = "task-2"
    lease_path.write_text(json.dumps(lease), encoding="utf-8")
    assert gate() is False
    assert gate.stop_reason == "lease_owner_changed_without_handoff"


def test_terminal_receipt_closes_only_matching_lease(tmp_path: Path) -> None:
    lease_path = tmp_path / "lease.json"
    expiry = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
    lease = _lease(expiry, lease_path)
    lease_path.write_text(json.dumps(lease), encoding="utf-8")
    identity = nullclaw_agent.capture_current_process_identity()

    receipt_path = nullclaw_agent.persist_terminal_receipt(
        lease_path,
        "renewable_lease_expired",
        expected_identity=identity,
        expected_lease_id="lease-1",
        expected_owner_id="task-1",
    )

    assert receipt_path is not None
    assert receipt_path.exists()
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    persisted = json.loads(lease_path.read_text(encoding="utf-8"))
    assert receipt["event"] == "child-terminal"
    assert receipt["stop_reason"] == "renewable_lease_expired"
    assert receipt["lease_update_state"] == "closed"
    assert persisted["state"] == "child_terminal"
    assert persisted["terminal_receipt_path"] == str(receipt_path)


def test_terminal_receipt_does_not_mutate_replaced_lease(tmp_path: Path) -> None:
    lease_path = tmp_path / "lease.json"
    expiry = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
    lease = _lease(expiry, lease_path)
    lease["lease_id"] = "replacement"
    lease["task_or_lease_id"] = "replacement"
    lease_path.write_text(json.dumps(lease), encoding="utf-8")

    receipt_path = nullclaw_agent.persist_terminal_receipt(
        lease_path,
        "lease_replaced",
        expected_identity=nullclaw_agent.capture_current_process_identity(),
        expected_lease_id="lease-1",
        expected_owner_id="task-1",
    )

    assert receipt_path is not None
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    persisted = json.loads(lease_path.read_text(encoding="utf-8"))
    assert receipt["lease_update_state"] == "identity_mismatch"
    assert persisted["state"] == "running"


def test_receipt_path_rejects_traversal_identifier(tmp_path: Path) -> None:
    with mock.patch.object(nullclaw_agent, "validate_lease_id", wraps=nullclaw_agent.validate_lease_id):
        try:
            nullclaw_agent.receipt_path_for(tmp_path / "lease.json", "../escape")
        except ValueError as exc:
            assert "filename-safe" in str(exc)
        else:
            raise AssertionError("traversal lease id was accepted")


def test_agent_server_rechecks_lifetime_and_closes_server() -> None:
    server = mock.Mock()
    continue_running = mock.Mock(side_effect=[True, False])
    with mock.patch.object(agent_server, "ensure_agent_token"):
        with mock.patch.object(agent_server, "NullClawState"):
            with mock.patch.object(agent_server, "build_handler"):
                with mock.patch.object(agent_server, "ThreadingHTTPServer", return_value=server):
                    agent_server.run_agent(
                        host="127.0.0.1",
                        port=17665,
                        continue_running=continue_running,
                    )

    assert server.timeout == 1.0
    assert server.daemon_threads is True
    assert server.block_on_close is False
    server.handle_request.assert_called_once()
    server.serve_forever.assert_not_called()
    server.server_close.assert_called_once()



def test_agent_handler_rejects_oversized_request_body_without_reading() -> None:
    handler_type = agent_server.build_handler(mock.Mock(), continue_running=lambda: True)
    handler = object.__new__(handler_type)
    handler.headers = {"Content-Length": str(agent_server.MAX_REQUEST_BODY_BYTES + 1)}
    handler.rfile = io.BytesIO(b"{}")

    with pytest.raises(ValueError, match="bounded local-agent limit"):
        handler._read_json()


def test_agent_handler_rejects_truncated_request_body() -> None:
    handler_type = agent_server.build_handler(mock.Mock(), continue_running=lambda: True)
    handler = object.__new__(handler_type)
    handler.headers = {"Content-Length": "10"}
    handler.rfile = io.BytesIO(b"{}")

    with pytest.raises(ValueError, match="ended before Content-Length"):
        handler._read_json()


def test_agent_handler_rejects_work_after_lifetime_expiry() -> None:
    handler_type = agent_server.build_handler(mock.Mock(), continue_running=lambda: False)
    handler = object.__new__(handler_type)
    with mock.patch.object(agent_server, "_json_response") as response:
        assert handler._reject_expired_lifetime() is True
    response.assert_called_once()



def test_active_request_tracker_closes_admission_and_proves_drain() -> None:
    tracker = agent_server.ActiveRequestTracker()
    assert tracker.try_enter(lambda: True) is True
    assert tracker.active_count == 1

    tracker.close_admission()
    assert tracker.shutdown_requested.is_set()
    assert tracker.try_enter(lambda: True) is False
    assert tracker.wait_for_drain(0.0) is False

    tracker.leave()
    assert tracker.wait_for_drain(0.0) is True
    assert tracker.active_count == 0
