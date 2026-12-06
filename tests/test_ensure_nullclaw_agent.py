from __future__ import annotations

import ctypes
import io
import json
import struct
from pathlib import Path
from typing import Any
from unittest import mock

import pytest

from scripts import ensure_nullclaw_agent as ensure_agent
from skill_arbiter import process_job


@pytest.fixture(autouse=True)
def _trusted_test_lease_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ensure_agent, "TRUSTED_LEASE_ROOT", tmp_path.resolve())


class FakeResponse:
    status = 200

    def __init__(self, payload: dict[str, object] | bytes | None = None) -> None:
        self.payload = payload or {"status": "ok", "service": "nullclaw-agent"}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        if isinstance(self.payload, bytes):
            return self.payload
        return json.dumps(self.payload).encode("utf-8")


def test_agent_url_uses_loopback_ready_path() -> None:
    assert ensure_agent.agent_url("127.0.0.1", 17665) == "http://127.0.0.1:17665/v1/ready"


def test_probe_agent_accepts_ready_payload() -> None:
    with mock.patch.object(ensure_agent.request, "urlopen", return_value=FakeResponse()):
        ok, payload = ensure_agent.probe_agent("127.0.0.1", 17665)

    assert ok is True
    assert payload["service"] == "nullclaw-agent"


def test_probe_agent_rejects_wrong_service_identity() -> None:
    with mock.patch.object(
        ensure_agent.request,
        "urlopen",
        return_value=FakeResponse({"status": "ok", "service": "other-service"}),
    ):
        ok, payload = ensure_agent.probe_agent("127.0.0.1", 17665)

    assert ok is False
    assert payload["service"] == "other-service"


def test_probe_agent_handles_unicode_decode_error() -> None:
    with mock.patch.object(ensure_agent.request, "urlopen", return_value=FakeResponse(b"\xff\xfe")):
        ok, payload = ensure_agent.probe_agent("127.0.0.1", 17665)

    assert ok is False
    assert "error" in payload


def test_ensure_agent_status_only_does_not_start_when_stopped() -> None:
    with mock.patch.object(ensure_agent, "probe_agent", return_value=(False, {"error": "refused"})):
        with mock.patch.object(ensure_agent, "start_wsl_tmux") as start_wsl:
            result = ensure_agent.ensure_agent(start=False)

    assert result["ok"] is False
    assert result["state"] == "stopped"
    start_wsl.assert_not_called()


def test_ensure_agent_uses_wsl_tmux_and_reports_started(tmp_path: Path) -> None:
    probes = iter([(False, {"error": "refused"}), (True, {"status": "ok"})])
    with mock.patch.object(ensure_agent, "probe_agent", side_effect=lambda *args, **kwargs: next(probes)):
        with mock.patch.object(ensure_agent, "is_wsl", return_value=True):
            with mock.patch.object(ensure_agent.shutil, "which", return_value="/usr/bin/tmux"):
                with mock.patch.object(ensure_agent, "start_wsl_tmux") as start_wsl:
                        result = ensure_agent.ensure_agent(
                            log_path=tmp_path / "agent.log",
                            lease_path=tmp_path / "lease.json",
                            wait_seconds=1.0,
                        )

    assert result["ok"] is True
    assert result["state"] == "started"
    assert result["mode"] == "wsl_tmux"
    start_wsl.assert_called_once()


def test_ensure_agent_falls_back_to_detached_python_when_wsl_lacks_tmux(tmp_path: Path) -> None:
    probes = iter([(False, {"error": "refused"}), (True, {"status": "ok"})])
    with mock.patch.object(ensure_agent, "probe_agent", side_effect=lambda *args, **kwargs: next(probes)):
        with mock.patch.object(ensure_agent, "is_wsl", return_value=True):
            with mock.patch.object(ensure_agent.shutil, "which", return_value=None):
                with mock.patch.object(ensure_agent, "start_detached_python") as start_detached:
                    result = ensure_agent.ensure_agent(
                        log_path=tmp_path / "agent.log",
                        lease_path=tmp_path / "lease.json",
                        wait_seconds=1.0,
                    )

    assert result["ok"] is True
    assert result["state"] == "started"
    assert result["mode"] == "detached_python"
    start_detached.assert_called_once()


def test_start_wsl_tmux_refuses_unleased_stale_session(tmp_path: Path) -> None:
    with mock.patch.object(ensure_agent.shutil, "which", return_value="/usr/bin/tmux"):
        with mock.patch.object(ensure_agent, "tmux_has_session", return_value=True):
            with mock.patch.object(ensure_agent, "kill_tmux_session") as kill_session:
                with pytest.raises(RuntimeError, match="no valid exact-owner lease"):
                    ensure_agent.start_wsl_tmux(
                        "127.0.0.1",
                        17665,
                        "skill-arbiter-private-agent",
                        tmp_path / "agent.log",
                        lease_path=tmp_path / "missing-lease.json",
                        owner_id="task-old",
                    )

    kill_session.assert_not_called()


def test_start_wsl_tmux_keeps_only_exact_owned_matching_session(tmp_path: Path) -> None:
    lease_path = tmp_path / "lease.json"
    lease = _lease()
    lease["owner_task_id"] = "task-old"
    lease["owner_id"] = "task-old"
    lease["tmux_session_id"] = "$1"
    lease_path.write_text(json.dumps(lease), encoding="utf-8")
    with mock.patch.object(ensure_agent.shutil, "which", return_value="/usr/bin/tmux"):
        with mock.patch.object(ensure_agent, "tmux_has_session", return_value=True):
            with mock.patch.object(ensure_agent, "tmux_session_id", return_value="$1"):
                with mock.patch.object(ensure_agent, "verify_lease_process", return_value=(True, [], {})):
                    with mock.patch.object(ensure_agent, "tmux_pane_pid", return_value=4321):
                        with mock.patch.object(ensure_agent, "tmux_session_matches_agent", return_value=True):
                            with mock.patch.object(ensure_agent, "probe_agent", return_value=(True, {"status": "ok"})):
                                with mock.patch.object(ensure_agent, "kill_tmux_session") as kill_session:
                                    result = ensure_agent.start_wsl_tmux(
                                        "127.0.0.1",
                                        17665,
                                        "skill-arbiter-private-agent",
                                        tmp_path / "agent.log",
                                        lease_path=lease_path,
                                        owner_id="task-old",
                                    )

    assert result["lease_id"] == "lease-1"
    kill_session.assert_not_called()


def test_start_wsl_tmux_restarts_only_after_exact_cleanup_and_releases_listener(tmp_path: Path) -> None:
    lease_path = tmp_path / "lease.json"
    lease = _lease()
    lease["owner_task_id"] = "task-old"
    lease["owner_id"] = "task-old"
    lease["tmux_session_id"] = "$1"
    lease_path.write_text(json.dumps(lease), encoding="utf-8")
    new_snapshot = {
        "pid": 5678,
        "create_time": 200.0,
        "executable_path": str(Path(ensure_agent.sys.executable).resolve()),
        "executable_sha256": ensure_agent.sha256_file(Path(ensure_agent.sys.executable).resolve()),
        "command": ensure_agent.launch_command("127.0.0.1", 17665, lease_path=lease_path),
        "command_sha256": ensure_agent.sha256_json(
            ensure_agent.launch_command("127.0.0.1", 17665, lease_path=lease_path)
        ),
    }
    with mock.patch.object(ensure_agent.shutil, "which", return_value="/usr/bin/tmux"):
        with mock.patch.object(ensure_agent, "tmux_has_session", side_effect=[True, False]):
            with mock.patch.object(ensure_agent, "tmux_session_id", side_effect=["$1", "$2"]):
                with mock.patch.object(ensure_agent, "verify_lease_process", return_value=(True, [], {})):
                    with mock.patch.object(ensure_agent, "tmux_pane_pid", side_effect=[4321, 5678]):
                        with mock.patch.object(ensure_agent, "tmux_session_matches_agent", return_value=True):
                            with mock.patch.object(ensure_agent, "probe_agent", return_value=(False, {"error": "hung"})):
                                with mock.patch.object(ensure_agent, "_verify_wsl_session_released", return_value={
                                    "ok": True,
                                    "session_released": True,
                                    "listener_bound": False,
                                    "listeners": [],
                                    "listener_error": "",
                                }):
                                    with mock.patch.object(ensure_agent, "process_snapshot", return_value=new_snapshot):
                                        with mock.patch.object(ensure_agent, "kill_tmux_session") as kill_session:
                                            with mock.patch.object(ensure_agent.subprocess, "run") as run:
                                                result = ensure_agent.start_wsl_tmux(
                                                    "127.0.0.1",
                                                    17665,
                                                    "skill-arbiter-private-agent",
                                                    tmp_path / "agent.log",
                                                    lease_path=lease_path,
                                                    owner_id="task-old",
                                                )

    kill_session.assert_called_once_with("$1")
    assert run.call_args.args[0][:3] == ["tmux", "new-session", "-d"]
    assert "--lease-path" in run.call_args.args[0][-1]
    assert result["pid"] == 5678
    assert result["start_mode"] == "wsl_tmux"
    assert result["tmux_session_id"] == "$2"

def test_default_tmux_session_is_scoped_for_nondefault_endpoint() -> None:
    assert (
        ensure_agent.tmux_session_for_endpoint("skill-arbiter-private-agent", "127.0.0.1", 17665)
        == "skill-arbiter-private-agent"
    )
    assert (
        ensure_agent.tmux_session_for_endpoint("skill-arbiter-private-agent", "127.0.0.1", 18000)
        == "skill-arbiter-private-agent-127-0-0-1-18000"
    )
    assert ensure_agent.tmux_session_for_endpoint("custom-agent", "127.0.0.1", 18000) == "custom-agent"


def test_ensure_agent_uses_endpoint_scoped_tmux_session(tmp_path: Path) -> None:
    probes = iter([(False, {"error": "refused"}), (True, {"status": "ok"})])
    with mock.patch.object(ensure_agent, "probe_agent", side_effect=lambda *args, **kwargs: next(probes)):
        with mock.patch.object(ensure_agent, "choose_start_mode", return_value="wsl_tmux"):
            with mock.patch.object(ensure_agent, "start_wsl_tmux") as start_wsl:
                result = ensure_agent.ensure_agent(
                    port=18000,
                    log_path=tmp_path / "agent.log",
                    lease_path=tmp_path / "lease.json",
                    wait_seconds=1.0,
                )

    assert result["ok"] is True
    assert result["session"] == "skill-arbiter-private-agent-127-0-0-1-18000"
    start_wsl.assert_called_once()
    assert start_wsl.call_args.args[2] == "skill-arbiter-private-agent-127-0-0-1-18000"


def test_tmux_session_matches_agent_requires_live_pane_process() -> None:
    seen_commands: list[list[str]] = []

    def fake_run(args, **kwargs):
        seen_commands.append(list(args))
        if args[:2] == ["tmux", "has-session"]:
            return mock.Mock(returncode=0)
        if args[:2] == ["tmux", "list-panes"]:
            return mock.Mock(returncode=0, stdout="1234\n")
        if args[:3] == ["ps", "-o", "args="]:
            return mock.Mock(
                returncode=0,
                stdout=f"{ensure_agent.sys.executable} scripts/nullclaw_agent.py --host 127.0.0.1 --port 17665\n",
            )
        raise AssertionError(f"unexpected command: {args}")

    with mock.patch.object(ensure_agent.shutil, "which", return_value="/usr/bin/tmux"):
        with mock.patch.object(ensure_agent.subprocess, "run", side_effect=fake_run):
            assert ensure_agent.tmux_session_matches_agent("skill-arbiter-private-agent", 17665) is True
    assert ["tmux", "has-session", "-t", "=skill-arbiter-private-agent"] in seen_commands
    assert ["tmux", "list-panes", "-t", "=skill-arbiter-private-agent", "-F", "#{pane_pid}"] in seen_commands


def test_kill_tmux_session_requires_immutable_target() -> None:
    with mock.patch.object(ensure_agent.subprocess, "run") as run:
        ensure_agent.kill_tmux_session("$7")

    assert run.call_args.args[0][:4] == ["tmux", "kill-session", "-t", "$7"]
    with pytest.raises(RuntimeError, match="immutable session id"):
        ensure_agent.kill_tmux_session("skill-arbiter-private-agent")


def test_tmux_session_id_is_immutable_and_validated() -> None:
    with mock.patch.object(
        ensure_agent.subprocess,
        "run",
        return_value=mock.Mock(returncode=0, stdout="$42\n", stderr=""),
    ):
        assert ensure_agent.tmux_session_id("skill-arbiter-private-agent") == "$42"

    with mock.patch.object(
        ensure_agent.subprocess,
        "run",
        return_value=mock.Mock(returncode=0, stdout="reusable-name\n", stderr=""),
    ):
        with pytest.raises(RuntimeError, match="immutable session id"):
            ensure_agent.tmux_session_id("skill-arbiter-private-agent")


def test_tmux_session_matches_agent_accepts_default_port_omission() -> None:
    def fake_run(args, **kwargs):
        if args[:2] == ["tmux", "has-session"]:
            return mock.Mock(returncode=0)
        if args[:2] == ["tmux", "list-panes"]:
            return mock.Mock(returncode=0, stdout="1234\n")
        if args[:3] == ["ps", "-o", "args="]:
            return mock.Mock(returncode=0, stdout=f"{ensure_agent.sys.executable} scripts/nullclaw_agent.py\n")
        raise AssertionError(f"unexpected command: {args}")

    with mock.patch.object(ensure_agent.shutil, "which", return_value="/usr/bin/tmux"):
        with mock.patch.object(ensure_agent.subprocess, "run", side_effect=fake_run):
            assert ensure_agent.tmux_session_matches_agent("skill-arbiter-private-agent", ensure_agent.DEFAULT_AGENT_PORT) is True
            assert ensure_agent.tmux_session_matches_agent("skill-arbiter-private-agent", 18000) is False


def test_tmux_session_rejects_historical_or_exited_pane() -> None:
    def fake_run(args, **kwargs):
        if args[:2] == ["tmux", "has-session"]:
            return mock.Mock(returncode=0)
        if args[:2] == ["tmux", "list-panes"]:
            return mock.Mock(returncode=0, stdout="1234\n")
        if args[:3] == ["ps", "-o", "args="]:
            return mock.Mock(returncode=0, stdout="bash\n")
        raise AssertionError(f"unexpected command: {args}")

    with mock.patch.object(ensure_agent.shutil, "which", return_value="/usr/bin/tmux"):
        with mock.patch.object(ensure_agent.subprocess, "run", side_effect=fake_run):
            assert ensure_agent.tmux_session_matches_agent("skill-arbiter-private-agent", 17665) is False


def test_detached_python_redirects_to_log(tmp_path: Path) -> None:
    fake_stdout = io.StringIO()
    log_path = tmp_path / "agent.log"
    original_open = Path.open

    def fake_open(path: Path, *args, **kwargs):
        if path == log_path:
            return fake_stdout
        return original_open(path, *args, **kwargs)

    with mock.patch.object(Path, "open", autospec=True, side_effect=fake_open):
        with mock.patch.object(ensure_agent.subprocess, "Popen") as popen:
            popen.return_value.pid = 1234
            with mock.patch.object(
                ensure_agent,
                "process_snapshot",
                return_value={
                    "pid": 1234,
                    "create_time": 123.5,
                    "executable_path": str(Path(ensure_agent.sys.executable).resolve()),
                    "executable_sha256": ensure_agent.sha256_file(Path(ensure_agent.sys.executable).resolve()),
                    "command": ensure_agent.launch_command(
                        "127.0.0.1",
                        17665,
                        lease_path=tmp_path / "lease.json",
                    ),
                    "command_sha256": ensure_agent.sha256_json(
                        ensure_agent.launch_command(
                            "127.0.0.1",
                            17665,
                            lease_path=tmp_path / "lease.json",
                        )
                    ),
                },
            ):
                lease = ensure_agent.start_detached_python(
                    "127.0.0.1",
                    17665,
                    log_path,
                    lease_path=tmp_path / "lease.json",
                    owner_id="task-123",
                )

    args = popen.call_args.args[0]
    assert args == [
        ensure_agent.sys.executable,
        "scripts/nullclaw_agent.py",
        "--host",
        "127.0.0.1",
        "--port",
        "17665",
        "--max-lifetime-seconds",
        str(ensure_agent.DEFAULT_CHILD_SHELF_LIFE_SECONDS),
        "--lease-path",
        str(tmp_path / "lease.json"),
    ]
    assert fake_stdout.closed is True
    assert lease["pid"] == 1234
    assert lease["owner_task_id"] == "task-123"
    assert lease["process_create_time"] == 123.5
    assert lease["executable_path"]
    assert lease["launch_spec_sha256"]
    assert json.loads((tmp_path / "lease.json").read_text(encoding="utf-8"))["lease_id"] == lease["lease_id"]


def test_ensure_agent_returns_structured_start_error(tmp_path: Path) -> None:
    with mock.patch.object(ensure_agent, "probe_agent", return_value=(False, {"error": "refused"})):
        with mock.patch.object(ensure_agent, "choose_start_mode", return_value="wsl_tmux"):
            with mock.patch.object(
                ensure_agent,
                "start_wsl_tmux",
                side_effect=ensure_agent.subprocess.CalledProcessError(1, ["tmux", "new-session"]),
            ):
                    result = ensure_agent.ensure_agent(
                        log_path=tmp_path / "agent.log",
                        lease_path=tmp_path / "lease.json",
                        wait_seconds=1.0,
                    )

    assert result["ok"] is False
    assert result["state"] == "start_error"
    assert result["mode"] == "wsl_tmux"
    assert "tmux" in result["error"]


def _lease(host: str = "127.0.0.1", port: int = 17665) -> dict[str, object]:
    spec = ensure_agent.launch_spec(host, port)
    command = ensure_agent.launch_command(host, port)
    return {
        "schema_version": ensure_agent.LEASE_SCHEMA_VERSION,
        "lease_id": "lease-1",
        "owner_task_id": "task-old",
        "pid": 4321,
        "process_create_time": 100.0,
        "executable_path": str(Path(ensure_agent.sys.executable).resolve()),
        "executable_sha256": spec["executable_sha256"],
        "process_command_sha256": ensure_agent.sha256_json(command),
        "launch_spec_sha256": ensure_agent.sha256_json(spec),
        "host": host,
        "port": port,
        "state": "starting",
    }


def test_duplicate_native_ensure_adopts_exact_lease_without_spawning(tmp_path: Path) -> None:
    probes = iter([(False, {"error": "refused"}), (True, {"status": "ok", "service": "nullclaw-agent"})])
    lease = _lease()
    with mock.patch.object(ensure_agent, "probe_agent", side_effect=lambda *args, **kwargs: next(probes)):
        with mock.patch.object(ensure_agent, "choose_start_mode", return_value="detached_python"):
            with mock.patch.object(
                ensure_agent,
                "reconcile_detached_lease",
                return_value={"ok": True, "state": "adopted", "lease": lease, "receipt_path": "receipt.json"},
            ):
                with mock.patch.object(ensure_agent, "start_detached_python") as start_detached:
                    result = ensure_agent.ensure_agent(
                        log_path=tmp_path / "agent.log",
                        lease_path=tmp_path / "lease.json",
                        owner_id="task-new",
                        wait_seconds=1.0,
                    )

    assert result["ok"] is True
    assert result["reconciled"] is True
    start_detached.assert_not_called()


def test_start_claim_prevents_concurrent_duplicate_spawn(tmp_path: Path) -> None:
    lease_path = tmp_path / "lease.json"
    first = ensure_agent.acquire_start_claim(lease_path, "task-one")
    try:
        second = ensure_agent.acquire_start_claim(lease_path, "task-two")
        assert first["ok"] is True
        assert second["ok"] is False
        assert second["state"] == "start_in_progress"
        assert second["owner_task_id"] == "task-one"
    finally:
        ensure_agent.release_start_claim(first)
    assert not ensure_agent.start_claim_path_for(lease_path).exists()


def test_restart_reclaims_stale_start_claim_without_touching_process(tmp_path: Path) -> None:
    lease_path = tmp_path / "lease.json"
    claim_path = ensure_agent.start_claim_path_for(lease_path)
    claim_path.mkdir(parents=True)
    (claim_path / "owner.json").write_text(
        json.dumps(
            {
                "schema_version": ensure_agent.LEASE_SCHEMA_VERSION,
                "claim_id": "old-claim",
                "owner_task_id": "dead-task",
                "pid": 1234,
                "process_create_time": 1.0,
                "executable_path": "old-python",
                "process_command_sha256": "old-command",
            }
        ),
        encoding="utf-8",
    )
    original_snapshot = ensure_agent.process_snapshot

    def snapshot(pid: int):
        if pid == 1234:
            raise ensure_agent.psutil.NoSuchProcess(pid)
        return original_snapshot(pid)

    with mock.patch.object(ensure_agent, "process_snapshot", side_effect=snapshot):
        claimed = ensure_agent.acquire_start_claim(lease_path, "new-task")
    try:
        assert claimed["ok"] is True
        persisted = json.loads((claim_path / "owner.json").read_text(encoding="utf-8"))
        assert persisted["owner_task_id"] == "new-task"
        assert persisted["claim_id"] != "old-claim"
    finally:
        ensure_agent.release_start_claim(claimed)


def test_restart_rejects_cross_owner_adoption_without_terminal_handoff(tmp_path: Path) -> None:
    lease = _lease()
    lease_path = tmp_path / "lease.json"
    lease_path.write_text(json.dumps(lease), encoding="utf-8")
    snapshot = {
        "pid": 4321,
        "create_time": 100.0,
        "executable_path": lease["executable_path"],
        "executable_sha256": lease["executable_sha256"],
        "command": ensure_agent.launch_command("127.0.0.1", 17665),
        "command_sha256": lease["process_command_sha256"],
    }
    with mock.patch.object(ensure_agent, "process_snapshot", return_value=snapshot):
        result = ensure_agent.reconcile_detached_lease(
            lease_path=lease_path,
            host="127.0.0.1",
            port=17665,
            owner_id="task-new",
        )

    persisted = json.loads(lease_path.read_text(encoding="utf-8"))
    assert result["ok"] is False
    assert result["state"] == "owner_handoff_required"
    assert persisted["owner_task_id"] == "task-old"


def test_successful_native_start_persists_running_lease_and_receipt(tmp_path: Path) -> None:
    probes = iter([(False, {"error": "refused"}), (True, {"status": "ok", "service": "nullclaw-agent"})])
    lease = _lease()
    lease_path = tmp_path / "lease.json"
    with mock.patch.object(ensure_agent, "probe_agent", side_effect=lambda *args, **kwargs: next(probes)):
        with mock.patch.object(ensure_agent, "choose_start_mode", return_value="detached_python"):
            with mock.patch.object(ensure_agent, "reconcile_detached_lease", return_value={"ok": True, "state": "absent"}):
                with mock.patch.object(ensure_agent, "start_detached_python", return_value=lease):
                    result = ensure_agent.ensure_agent(
                        log_path=tmp_path / "agent.log",
                        lease_path=lease_path,
                        owner_id="task-new",
                        wait_seconds=1.0,
                    )

    persisted = json.loads(lease_path.read_text(encoding="utf-8"))
    assert result["ok"] is True
    assert result["state"] == "started"
    assert persisted["state"] == "running"
    assert persisted["ready_timestamp"]
    receipts = list((tmp_path / "receipts").glob("lease-1-ready.json"))
    assert len(receipts) == 1


def test_native_timeout_cleans_only_the_recorded_launch(tmp_path: Path) -> None:
    lease = _lease()
    cleanup = {"ok": True, "state": "cleaned", "receipt_path": str(tmp_path / "receipt.json")}
    with mock.patch.object(ensure_agent, "probe_agent", return_value=(False, {"error": "refused"})):
        with mock.patch.object(ensure_agent, "choose_start_mode", return_value="detached_python"):
            with mock.patch.object(ensure_agent, "reconcile_detached_lease", return_value={"ok": True, "state": "absent"}):
                with mock.patch.object(ensure_agent, "start_detached_python", return_value=lease):
                    with mock.patch.object(ensure_agent, "terminate_owned_process_tree", return_value=cleanup) as terminate:
                        result = ensure_agent.ensure_agent(
                            log_path=tmp_path / "agent.log",
                            lease_path=tmp_path / "lease.json",
                            owner_id="task-new",
                            wait_seconds=0.1,
                        )

    assert result["state"] == "start_timeout_cleaned"
    assert result["cleanup"] == cleanup
    terminate.assert_called_once()
    assert terminate.call_args.args[0]["lease_id"] == "lease-1"


def test_cleanup_failure_is_visible_and_retryable(tmp_path: Path) -> None:
    lease = _lease()
    cleanup = {
        "ok": False,
        "state": "cleanup_incomplete",
        "remaining_owned_processes": [{"pid": 4321, "create_time": 100.0}],
        "receipt_path": str(tmp_path / "receipt.json"),
    }
    with mock.patch.object(ensure_agent, "probe_agent", return_value=(False, {"error": "refused"})):
        with mock.patch.object(ensure_agent, "choose_start_mode", return_value="detached_python"):
            with mock.patch.object(ensure_agent, "reconcile_detached_lease", return_value={"ok": True, "state": "absent"}):
                with mock.patch.object(ensure_agent, "start_detached_python", return_value=lease):
                    with mock.patch.object(ensure_agent, "terminate_owned_process_tree", return_value=cleanup):
                        result = ensure_agent.ensure_agent(
                            log_path=tmp_path / "agent.log",
                            lease_path=tmp_path / "lease.json",
                            wait_seconds=0.1,
                        )

    assert result["ok"] is False
    assert result["state"] == "start_timeout"
    assert result["cleanup"]["state"] == "cleanup_incomplete"
    assert result["cleanup"]["remaining_owned_processes"]


def test_stale_pid_reuse_is_rejected_with_receipt(tmp_path: Path) -> None:
    lease = _lease()
    reused = {
        "pid": 4321,
        "create_time": 200.0,
        "executable_path": str(tmp_path / "unrelated-python.exe"),
        "executable_sha256": "different-executable",
        "command": ["python", "unrelated.py"],
        "command_sha256": ensure_agent.sha256_json(["python", "unrelated.py"]),
    }
    with mock.patch.object(ensure_agent, "process_snapshot", return_value=reused):
        result = ensure_agent.terminate_owned_process_tree(
            lease,
            lease_path=tmp_path / "lease.json",
            host="127.0.0.1",
            port=17665,
        )

    assert result["ok"] is False
    assert result["state"] == "ownership_mismatch"
    assert "creation_time_mismatch" in result["issues"]
    assert "executable_path_mismatch" in result["issues"]
    assert Path(result["receipt_path"]).exists()


def test_crashed_child_is_recorded_as_already_exited(tmp_path: Path) -> None:
    lease = _lease()
    with mock.patch.object(
        ensure_agent,
        "verify_lease_process",
        return_value=(False, ["process_absent:NoSuchProcess"], None),
    ):
        with mock.patch.object(
            ensure_agent,
            "endpoint_listener_snapshot",
            return_value={"ok": True, "bound": False, "listeners": [], "error": ""},
        ):
            result = ensure_agent.terminate_owned_process_tree(
                lease,
                lease_path=tmp_path / "lease.json",
                host="127.0.0.1",
                port=17665,
            )

    assert result["ok"] is True
    assert result["state"] == "already_exited"
    assert Path(result["receipt_path"]).exists()


def _absent_root_cleanup(tmp_path: Path, lease: dict, job_env: _FakeJobKernel32) -> dict:
    with mock.patch.object(
        ensure_agent,
        "verify_lease_process",
        return_value=(False, ["process_absent:NoSuchProcess"], None),
    ):
        with mock.patch.object(
            ensure_agent,
            "endpoint_listener_snapshot",
            return_value={"ok": True, "bound": False, "listeners": [], "error": ""},
        ):
            return ensure_agent.terminate_owned_process_tree(
                lease,
                lease_path=tmp_path / "lease.json",
                host="127.0.0.1",
                port=17665,
            )


def test_absent_root_terminates_recorded_job(tmp_path: Path, _windows_job_env: _FakeJobKernel32) -> None:
    lease = _lease()
    job_name = process_job.job_name_for_lease(str(lease["lease_id"]))
    lease["job_object_name"] = job_name
    _windows_job_env.jobs[job_name] = {"handle": 777, "members": {4322, 4323}}

    result = _absent_root_cleanup(tmp_path, lease, _windows_job_env)

    # The orphaned job-owned descendants are reaped before root absence
    # is accepted as terminal.
    assert ("TerminateJobObject", 777, 1) in _windows_job_env.calls
    assert _windows_job_env.jobs[job_name]["members"] == set()
    assert result["ok"] is True
    assert result["state"] == "cleaned"
    assert result["issues"] == []


def test_absent_root_with_ambiguous_job_name_never_claims_exited(
    tmp_path: Path, _windows_job_env: _FakeJobKernel32
) -> None:
    lease = _lease()
    lease["job_object_name"] = "Local\\someone-elses-job"

    result = _absent_root_cleanup(tmp_path, lease, _windows_job_env)

    assert not any(call[0] == "TerminateJobObject" for call in _windows_job_env.calls)
    assert result["ok"] is False
    assert result["state"] == "cleanup_incomplete"
    assert "job_identity_mismatch" in result["issues"]


def test_absent_root_without_recorded_job_keeps_legacy_behavior(
    tmp_path: Path, _windows_job_env: _FakeJobKernel32
) -> None:
    lease = _lease()
    job_name = process_job.job_name_for_lease(str(lease["lease_id"]))
    lease["job_object_name"] = job_name
    # The job no longer exists: nothing to reap, legacy already_exited stands.
    assert job_name not in _windows_job_env.jobs

    result = _absent_root_cleanup(tmp_path, lease, _windows_job_env)

    assert not any(call[0] == "TerminateJobObject" for call in _windows_job_env.calls)
    assert result["ok"] is True
    assert result["state"] == "already_exited"


def test_ready_existing_endpoint_never_relaunches(tmp_path: Path) -> None:
    with mock.patch.object(
        ensure_agent,
        "probe_agent",
        return_value=(True, {"status": "ok", "service": "nullclaw-agent"}),
    ):
        with mock.patch.object(ensure_agent, "start_detached_python") as start_detached:
            result = ensure_agent.ensure_agent(lease_path=tmp_path / "lease.json")

    assert result["state"] == "running"
    start_detached.assert_not_called()


class _FakeOwnedProcess:
    def __init__(self, pid: int, created: float, children: list["_FakeOwnedProcess"] | None = None) -> None:
        self.pid = pid
        self.created = created
        self._children = children or []
        self.terminated = 0
        self.killed = 0
        self.running = True

    def children(self, recursive: bool = True):
        return list(self._children)

    def create_time(self):
        return self.created

    def terminate(self):
        self.terminated += 1
        self.running = False

    def kill(self):
        self.killed += 1
        self.running = False

    def is_running(self):
        return self.running


class _FakeStableProcessSignal:
    def __init__(self, process: _FakeOwnedProcess) -> None:
        self.process = process
        self.pid = process.pid
        self.expected_create_time = process.created
        self.closed = False

    def terminate(self) -> None:
        self.process.terminate()

    def kill(self) -> None:
        self.process.kill()

    def wait(self, timeout: float) -> bool:
        return not self.process.running

    def is_alive(self) -> bool:
        return self.process.running

    def close(self) -> None:
        self.closed = True


def test_tree_cleanup_leaves_same_name_unrelated_process_untouched(tmp_path: Path) -> None:
    child = _FakeOwnedProcess(4322, 101.0)
    root = _FakeOwnedProcess(4321, 100.0, [child])
    unrelated = _FakeOwnedProcess(9999, 90.0)
    lease = _lease()

    with mock.patch.object(
        ensure_agent,
        "verify_lease_process",
        return_value=(True, [], {"pid": 4321, "create_time": 100.0}),
    ):
        with mock.patch.object(ensure_agent.psutil, "Process", return_value=root):
            with mock.patch.object(
                ensure_agent,
                "process_snapshot_from_process",
                return_value={
                    "pid": 4321,
                    "create_time": 100.0,
                    "executable_path": lease["executable_path"],
                    "executable_sha256": lease["executable_sha256"],
                    "command": ensure_agent.launch_command("127.0.0.1", 17665),
                    "command_sha256": lease["process_command_sha256"],
                },
            ):
                owned_by_pid = {root.pid: root, child.pid: child}
                with mock.patch.object(
                    ensure_agent,
                    "open_stable_process_signal",
                    side_effect=lambda pid, _created: _FakeStableProcessSignal(owned_by_pid[pid]),
                ):
                    with mock.patch.object(
                        ensure_agent,
                        "endpoint_listener_snapshot",
                        return_value={"ok": True, "bound": False, "listeners": [], "error": ""},
                    ):
                        result = ensure_agent.terminate_owned_process_tree(
                            lease,
                            lease_path=tmp_path / "lease.json",
                            host="127.0.0.1",
                            port=17665,
                        )

    assert result["ok"] is True
    assert root.terminated == 1
    assert child.terminated == 1
    assert unrelated.terminated == 0
    assert unrelated.killed == 0



def test_healthy_endpoint_reconciles_exact_lease_before_returning(tmp_path: Path) -> None:
    lease = _lease()
    lease_path = tmp_path / "lease.json"
    lease_path.write_text(json.dumps(lease), encoding="utf-8")
    reconciliation = {
        "ok": True,
        "state": "adopted",
        "lease": lease,
        "receipt_path": str(tmp_path / "adopted.json"),
    }
    with mock.patch.object(
        ensure_agent,
        "probe_agent",
        return_value=(True, {"status": "ok", "service": "nullclaw-agent"}),
    ):
        with mock.patch.object(
            ensure_agent,
            "reconcile_detached_lease",
            return_value=reconciliation,
        ) as reconcile:
            with mock.patch.object(ensure_agent, "start_detached_python") as start_detached:
                result = ensure_agent.ensure_agent(
                    lease_path=lease_path,
                    owner_id="task-new",
                )

    assert result["ok"] is True
    assert result["state"] == "running"
    assert result["ownership_state"] == "exact_lease"
    assert result["reconciled"] is True
    reconcile.assert_called_once()
    start_detached.assert_not_called()


def test_healthy_unleased_endpoint_is_explicitly_unowned(tmp_path: Path) -> None:
    with mock.patch.object(
        ensure_agent,
        "probe_agent",
        return_value=(True, {"status": "ok", "service": "nullclaw-agent"}),
    ):
        with mock.patch.object(ensure_agent, "start_detached_python") as start_detached:
            result = ensure_agent.ensure_agent(lease_path=tmp_path / "missing-lease.json")

    assert result["ok"] is True
    assert result["state"] == "running"
    assert result["ownership_state"] == "unowned"
    start_detached.assert_not_called()


@pytest.mark.parametrize(
    "inspection_error",
    [
        ensure_agent.psutil.AccessDenied(pid=4321),
        ensure_agent.psutil.ZombieProcess(pid=4321),
        OSError("inspection unavailable"),
    ],
)
def test_process_inspection_failure_preserves_lease_and_blocks_relaunch(
    tmp_path: Path,
    inspection_error: BaseException,
) -> None:
    lease = _lease()
    lease_path = tmp_path / "lease.json"
    lease_path.write_text(json.dumps(lease), encoding="utf-8")
    with mock.patch.object(ensure_agent, "process_snapshot", side_effect=inspection_error):
        result = ensure_agent.reconcile_detached_lease(
            lease_path=lease_path,
            host="127.0.0.1",
            port=17665,
            owner_id="task-new",
        )

    persisted = json.loads(lease_path.read_text(encoding="utf-8"))
    assert result["ok"] is False
    assert result["state"] == "inspection_failed"
    assert persisted["pid"] == lease["pid"]
    assert persisted["state"] == "starting"


def test_start_claim_inspection_failure_keeps_claim_fail_closed(tmp_path: Path) -> None:
    lease_path = tmp_path / "lease.json"
    claim_path = ensure_agent.start_claim_path_for(lease_path)
    claim_path.mkdir(parents=True)
    claim_file = claim_path / "owner.json"
    claim_file.write_text(
        json.dumps(
            {
                "schema_version": ensure_agent.LEASE_SCHEMA_VERSION,
                "claim_id": "active-claim",
                "owner_task_id": "task-old",
                "pid": 1234,
                "process_create_time": 1.0,
                "executable_path": "python.exe",
                "process_command_sha256": "command",
            }
        ),
        encoding="utf-8",
    )
    with mock.patch.object(
        ensure_agent,
        "process_snapshot",
        side_effect=ensure_agent.psutil.AccessDenied(pid=1234),
    ):
        result = ensure_agent.acquire_start_claim(lease_path, "task-new")

    assert result["ok"] is False
    assert result["state"] == "start_claim_inspection_failed"
    assert claim_file.exists()


def test_reopened_root_pid_reuse_is_rejected_before_tree_capture(tmp_path: Path) -> None:
    lease = _lease()
    root = mock.Mock(pid=4321)
    reused = {
        "pid": 4321,
        "create_time": 200.0,
        "executable_path": str(tmp_path / "unrelated-python.exe"),
        "executable_sha256": "unrelated",
        "command": ["python", "unrelated.py"],
        "command_sha256": ensure_agent.sha256_json(["python", "unrelated.py"]),
    }
    with mock.patch.object(
        ensure_agent,
        "verify_lease_process",
        return_value=(True, [], {"pid": 4321, "create_time": 100.0}),
    ):
        with mock.patch.object(ensure_agent.psutil, "Process", return_value=root):
            with mock.patch.object(ensure_agent, "process_snapshot_from_process", return_value=reused):
                result = ensure_agent.terminate_owned_process_tree(
                    lease,
                    lease_path=tmp_path / "lease.json",
                    host="127.0.0.1",
                    port=17665,
                )

    assert result["ok"] is False
    assert result["state"] == "ownership_mismatch"
    root.children.assert_not_called()
    root.terminate.assert_not_called()


def test_lease_finalization_failure_reaps_exact_spawned_child(tmp_path: Path) -> None:
    lease_path = tmp_path / "lease.json"
    process = mock.Mock(pid=1234)
    snapshot = {
        "pid": 1234,
        "create_time": 123.5,
        "executable_path": str(Path(ensure_agent.sys.executable).resolve()),
        "executable_sha256": ensure_agent.sha256_file(Path(ensure_agent.sys.executable).resolve()),
        "command": ensure_agent.launch_command(
            "127.0.0.1",
            17665,
            lease_path=lease_path,
        ),
        "command_sha256": ensure_agent.sha256_json(
            ensure_agent.launch_command(
                "127.0.0.1",
                17665,
                lease_path=lease_path,
            )
        ),
    }
    original_write = ensure_agent.atomic_write_json
    writes = 0

    def fail_final_lease(path: Path, payload: dict[str, object]) -> None:
        nonlocal writes
        writes += 1
        if writes == 2:
            raise OSError("disk full")
        original_write(path, payload)

    with mock.patch.object(ensure_agent.subprocess, "Popen", return_value=process):
        with mock.patch.object(ensure_agent, "process_snapshot", return_value=snapshot):
            with mock.patch.object(ensure_agent, "atomic_write_json", side_effect=fail_final_lease):
                with mock.patch.object(
                    ensure_agent,
                    "terminate_owned_process_tree",
                    return_value={"ok": True, "state": "cleaned"},
                ) as cleanup:
                    with pytest.raises(RuntimeError, match="lease persistence failed"):
                        ensure_agent.start_detached_python(
                            "127.0.0.1",
                            17665,
                            tmp_path / "agent.log",
                            lease_path=lease_path,
                            owner_id="task-new",
                        )

    cleanup.assert_called_once()
    process.wait.assert_called()


def test_cleanup_requires_socket_release_not_readiness_failure(tmp_path: Path) -> None:
    lease = _lease()
    root = _FakeOwnedProcess(4321, 100.0)
    matching = {
        "pid": 4321,
        "create_time": 100.0,
        "executable_path": lease["executable_path"],
        "executable_sha256": lease["executable_sha256"],
        "command": ensure_agent.launch_command("127.0.0.1", 17665),
        "command_sha256": lease["process_command_sha256"],
    }
    with mock.patch.object(
        ensure_agent,
        "verify_lease_process",
        return_value=(True, [], matching),
    ):
        with mock.patch.object(ensure_agent.psutil, "Process", return_value=root):
            with mock.patch.object(ensure_agent, "process_snapshot_from_process", return_value=matching):
                with mock.patch.object(
                    ensure_agent,
                    "open_stable_process_signal",
                    return_value=_FakeStableProcessSignal(root),
                ):
                    with mock.patch.object(
                        ensure_agent,
                        "endpoint_listener_snapshot",
                        return_value={
                            "ok": True,
                            "bound": True,
                            "listeners": [{"pid": 9876, "address": "0.0.0.0", "port": 17665}],
                            "error": "",
                        },
                    ):
                        result = ensure_agent.terminate_owned_process_tree(
                            lease,
                            lease_path=tmp_path / "lease.json",
                            host="127.0.0.1",
                            port=17665,
                        )

    assert result["ok"] is False
    assert result["state"] == "cleanup_incomplete"
    assert result["listener_bound"] is True


def test_late_readiness_finalizes_lease_and_ready_receipt(tmp_path: Path) -> None:
    lease = _lease()
    lease_path = tmp_path / "lease.json"
    probes = iter(
        [
            (False, {"error": "refused"}),
            (True, {"status": "ok", "service": "nullclaw-agent"}),
        ]
    )
    with mock.patch.object(
        ensure_agent,
        "probe_agent",
        side_effect=lambda *args, **kwargs: next(probes),
    ):
        with mock.patch.object(ensure_agent, "choose_start_mode", return_value="detached_python"):
            with mock.patch.object(
                ensure_agent,
                "reconcile_detached_lease",
                return_value={"ok": True, "state": "absent"},
            ):
                with mock.patch.object(ensure_agent, "start_detached_python", return_value=lease):
                    with mock.patch.object(ensure_agent.time, "monotonic", side_effect=[0.0, 1.0]):
                        result = ensure_agent.ensure_agent(
                            lease_path=lease_path,
                            log_path=tmp_path / "agent.log",
                            owner_id="task-new",
                            wait_seconds=0.1,
                        )

    persisted = json.loads(lease_path.read_text(encoding="utf-8"))
    assert result["ok"] is True
    assert result["state"] == "started"
    assert persisted["state"] == "running"
    assert persisted["ready_timestamp"]
    assert Path(result["ready_receipt_path"]).exists()



def test_native_launch_persists_finite_renewable_shelf_life(tmp_path: Path) -> None:
    lease_path = tmp_path / "lease.json"
    process = mock.Mock(pid=1234)
    command = ensure_agent.launch_command(
        "127.0.0.1",
        17665,
        lease_path=lease_path,
    )
    snapshot = {
        "pid": 1234,
        "create_time": 123.5,
        "executable_path": str(Path(ensure_agent.sys.executable).resolve()),
        "executable_sha256": ensure_agent.sha256_file(Path(ensure_agent.sys.executable).resolve()),
        "command": command,
        "command_sha256": ensure_agent.sha256_json(command),
    }
    with mock.patch.object(ensure_agent.subprocess, "Popen", return_value=process) as popen:
        with mock.patch.object(ensure_agent, "process_snapshot", return_value=snapshot):
            lease = ensure_agent.start_detached_python(
                "127.0.0.1",
                17665,
                tmp_path / "agent.log",
                lease_path=lease_path,
                owner_id="task-new",
            )

    assert lease["shelf_life_seconds"] == float(ensure_agent.DEFAULT_CHILD_SHELF_LIFE_SECONDS)
    assert lease["lease_expires_at"]
    assert lease["stop_reason"] == "lease_expired_or_owner_cleanup"
    assert lease["next_skill"] == ""
    assert lease["owner_id"] == "task-new"
    assert lease["task_or_lease_id"] == lease["lease_id"]
    assert lease["lifetime_class"] == "resident_detached"
    assert lease["expected_terminal_event"] == "child-terminal"
    assert lease["descendant_ownership"] == "exact_process_tree_from_recorded_root"
    assert lease["heartbeat_or_bounded_observation"] == "renewable_lease_checked_each_second"
    assert "--max-lifetime-seconds" in popen.call_args.args[0]
    assert "--lease-path" in popen.call_args.args[0]



def test_receipt_path_rejects_traversal_lease_id(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="filename-safe"):
        ensure_agent.receipt_path_for(tmp_path / "lease.json", "../escape", "ready")


def test_read_lease_rejects_symlink_alias(tmp_path: Path) -> None:
    target = tmp_path / "target.json"
    target.write_text(json.dumps({"schema_version": 1, "lease_id": "lease-1"}), encoding="utf-8")
    alias = tmp_path / "alias.json"
    try:
        alias.symlink_to(target)
    except OSError:
        pytest.skip("symlink creation is not available")
    lease, error = ensure_agent.read_lease(alias)
    assert lease is None
    assert error and "symlinked lifecycle path" in error


def test_malformed_shelf_life_fails_closed_as_structured_mismatch(tmp_path: Path) -> None:
    lease = _lease()
    lease["shelf_life_seconds"] = {"not": "numeric"}
    snapshot = {
        "pid": 4321,
        "create_time": 100.0,
        "executable_path": lease["executable_path"],
        "executable_sha256": lease["executable_sha256"],
        "command": ensure_agent.launch_command("127.0.0.1", 17665),
        "command_sha256": lease["process_command_sha256"],
    }
    issues = ensure_agent.lease_snapshot_issues(
        lease,
        snapshot,
        host="127.0.0.1",
        port=17665,
    )
    assert "shelf_life_invalid" in issues


def test_readiness_persistence_failure_cleans_exact_child_and_returns_structured_error(
    tmp_path: Path,
) -> None:
    lease = _lease()
    lease_path = tmp_path / "lease.json"
    cleanup = {"ok": True, "state": "cleaned", "receipt_path": str(tmp_path / "receipt.json")}
    with mock.patch.object(ensure_agent, "finalize_native_readiness", side_effect=OSError("disk full")):
        with mock.patch.object(
            ensure_agent,
            "terminate_owned_process_tree",
            return_value=cleanup,
        ) as terminate:
            with mock.patch.object(ensure_agent, "persist_receipt"):
                result = ensure_agent.finalize_readiness_or_cleanup(
                    lease,
                    lease_path=lease_path,
                    host="127.0.0.1",
                    port=17665,
                    payload={"status": "ok"},
                    reconciled=False,
                )

    assert result["ok"] is False
    assert result["state"] == "readiness_finalize_error_cleaned"
    assert result["cleanup"] == cleanup
    terminate.assert_called_once()



def test_cleanup_fails_closed_when_stable_os_identity_cannot_be_opened(tmp_path: Path) -> None:
    lease = _lease()
    root = _FakeOwnedProcess(4321, 100.0)
    matching = {
        "pid": 4321,
        "create_time": 100.0,
        "executable_path": lease["executable_path"],
        "executable_sha256": lease["executable_sha256"],
        "command": ensure_agent.launch_command("127.0.0.1", 17665),
        "command_sha256": lease["process_command_sha256"],
    }
    with mock.patch.object(
        ensure_agent,
        "verify_lease_process",
        return_value=(True, [], matching),
    ):
        with mock.patch.object(ensure_agent.psutil, "Process", return_value=root):
            with mock.patch.object(ensure_agent, "process_snapshot_from_process", return_value=matching):
                with mock.patch.object(
                    ensure_agent,
                    "open_stable_process_signal",
                    side_effect=RuntimeError("identity changed before handle open"),
                ):
                    result = ensure_agent.terminate_owned_process_tree(
                        lease,
                        lease_path=tmp_path / "lease.json",
                        host="127.0.0.1",
                        port=17665,
                    )

    assert result["ok"] is False
    assert result["state"] == "cleanup_incomplete"
    assert any("stable_handle_failed" in issue for issue in result["issues"])
    assert root.terminated == 0
    assert root.killed == 0


def test_windows_access_denied_aborts_before_any_tree_signal(tmp_path: Path) -> None:
    child = _FakeOwnedProcess(4322, 101.0)
    root = _FakeOwnedProcess(4321, 100.0, [child])
    lease = _lease()
    matching = {
        "pid": root.pid,
        "create_time": root.created,
        "executable_path": lease["executable_path"],
        "executable_sha256": lease["executable_sha256"],
        "command": ensure_agent.launch_command("127.0.0.1", 17665),
        "command_sha256": lease["process_command_sha256"],
    }
    opened_child_handle = _FakeStableProcessSignal(child)

    def open_signal(pid: int, _created: float):
        if pid == child.pid:
            return opened_child_handle
        ensure_agent._raise_windows_open_process_error(
            pid,
            ensure_agent.WINDOWS_ERROR_ACCESS_DENIED,
        )
        raise AssertionError("unreachable")

    with mock.patch.object(
        ensure_agent,
        "verify_lease_process",
        return_value=(True, [], matching),
    ):
        with mock.patch.object(ensure_agent.psutil, "Process", return_value=root):
            with mock.patch.object(ensure_agent, "process_snapshot_from_process", return_value=matching):
                with mock.patch.object(
                    ensure_agent,
                    "open_stable_process_signal",
                    side_effect=open_signal,
                ):
                    result = ensure_agent.terminate_owned_process_tree(
                        lease,
                        lease_path=tmp_path / "lease.json",
                        host="127.0.0.1",
                        port=17665,
                    )

    assert result["ok"] is False
    assert result["state"] == "cleanup_incomplete"
    assert any(
        f"stable_handle_failed:{root.pid}:OSError" in issue
        for issue in result["issues"]
    )
    assert opened_child_handle.closed is True
    assert root.terminated == 0
    assert root.killed == 0
    assert child.terminated == 0
    assert child.killed == 0


def test_wsl_launch_without_immutable_session_id_never_claims_reaped(tmp_path: Path) -> None:
    lease_path = tmp_path / "lease.json"
    observed = {
        "ok": True,
        "session_released": True,
        "listener_bound": False,
        "listeners": [],
        "listener_error": "",
    }

    with mock.patch.object(ensure_agent.shutil, "which", return_value="/usr/bin/tmux"):
        with mock.patch.object(ensure_agent, "tmux_has_session", return_value=False):
            with mock.patch.object(ensure_agent.subprocess, "run"):
                with mock.patch.object(
                    ensure_agent,
                    "tmux_session_id",
                    side_effect=RuntimeError("immutable session id unavailable"),
                ):
                    with mock.patch.object(
                        ensure_agent,
                        "_verify_wsl_session_released",
                        return_value=observed,
                    ):
                        with pytest.raises(RuntimeError, match="launch_failed_cleanup_incomplete"):
                            ensure_agent.start_wsl_tmux(
                                "127.0.0.1",
                                17665,
                                "skill-arbiter-private-agent",
                                tmp_path / "agent.log",
                                lease_path=lease_path,
                                owner_id="task-old",
                            )

    terminal = json.loads(lease_path.read_text(encoding="utf-8"))
    assert terminal["state"] == "launch_failed_cleanup_incomplete"
    assert terminal["cleanup"]["ok"] is False
    assert terminal["cleanup"]["immutable_session_id_available"] is False
    assert terminal["cleanup"]["cleanup_proof"] == "missing_immutable_session_id"


class _FakeJobKernel32:
    """Minimal in-memory kernel32 model for the ensure-agent integration tests."""

    def __init__(self) -> None:
        self.jobs: dict[str, dict[str, Any]] = {}
        self.calls: list[tuple[Any, ...]] = []
        self.fail_assign = False

    def get_last_error(self) -> int:
        return 5

    def OpenJobObjectW(self, access: int, inherit: bool, name: str) -> int:
        self.calls.append(("OpenJobObjectW", name))
        job = self.jobs.get(name)
        return job["handle"] if job else 0

    def CreateJobObjectW(self, attrs: Any, name: str) -> int:
        self.calls.append(("CreateJobObjectW", name))
        handle = 100 + len(self.jobs)
        self.jobs[name] = {"handle": handle, "members": set()}
        return handle

    def OpenProcess(self, access: int, inherit: bool, pid: int) -> int:
        return 5000 + int(pid)

    def _job_for_handle(self, job_handle: int) -> dict[str, Any] | None:
        for job in self.jobs.values():
            if job["handle"] == job_handle:
                return job
        return None

    def AssignProcessToJobObject(self, job_handle: int, proc_handle: int) -> bool:
        self.calls.append(("AssignProcessToJobObject", job_handle, proc_handle))
        if self.fail_assign:
            return False
        job = self._job_for_handle(job_handle)
        assert job is not None
        job["members"].add(int(proc_handle) - 5000)
        return True

    def IsProcessInJob(self, proc_handle: int, job_handle: int, result_ptr: Any) -> bool:
        job = self._job_for_handle(job_handle)
        if job is None:
            return False
        result_ptr.contents.value = (int(proc_handle) - 5000) in job["members"]
        return True

    def TerminateJobObject(self, job_handle: int, code: int) -> bool:
        self.calls.append(("TerminateJobObject", job_handle, code))
        job = self._job_for_handle(job_handle)
        assert job is not None
        job["members"].clear()
        return True

    def QueryInformationJobObject(
        self,
        job_handle: int,
        info_class: int,
        buf: Any,
        buf_len: int,
        returned_ptr: Any,
    ) -> bool:
        job = self._job_for_handle(job_handle)
        assert job is not None
        members = sorted(job["members"])
        entry = ctypes.sizeof(ctypes.c_void_p)
        listed = min(len(members), max(0, (buf_len - 8) // entry))
        struct.pack_into("<II", buf, 0, len(members), listed)
        for index, pid in enumerate(members[:listed]):
            struct.pack_into("<Q", buf, 8 + index * entry, pid)
        returned_ptr.contents.value = 8 + listed * entry
        return True

    def CloseHandle(self, handle: int) -> bool:
        self.calls.append(("CloseHandle", handle))
        return True


@pytest.fixture()
def _windows_job_env(monkeypatch: pytest.MonkeyPatch) -> _FakeJobKernel32:
    fake = _FakeJobKernel32()
    monkeypatch.setattr(process_job, "_is_windows", lambda: True)
    monkeypatch.setattr(process_job, "_load_kernel32", lambda: (fake, fake.get_last_error))
    return fake


def _spawn_snapshot(tmp_path: Path) -> dict[str, object]:
    command = ensure_agent.launch_command("127.0.0.1", 17665, lease_path=tmp_path / "lease.json")
    return {
        "pid": 1234,
        "create_time": 123.5,
        "executable_path": str(Path(ensure_agent.sys.executable).resolve()),
        "executable_sha256": ensure_agent.sha256_file(Path(ensure_agent.sys.executable).resolve()),
        "command": command,
        "command_sha256": ensure_agent.sha256_json(command),
    }


def _mocked_spawn(tmp_path: Path, log_path: Path):
    fake_stdout = io.StringIO()
    original_open = Path.open

    def fake_open(path: Path, *args, **kwargs):
        if path == log_path:
            return fake_stdout
        return original_open(path, *args, **kwargs)

    return mock.patch.object(Path, "open", autospec=True, side_effect=fake_open)


def test_spawn_assigns_job_object_on_windows(tmp_path: Path, _windows_job_env: _FakeJobKernel32) -> None:
    log_path = tmp_path / "agent.log"
    with _mocked_spawn(tmp_path, log_path):
        with mock.patch.object(ensure_agent.subprocess, "Popen") as popen:
            popen.return_value.pid = 1234
            with mock.patch.object(ensure_agent, "process_snapshot", return_value=_spawn_snapshot(tmp_path)):
                lease = ensure_agent.start_detached_python(
                    "127.0.0.1",
                    17665,
                    log_path,
                    lease_path=tmp_path / "lease.json",
                    owner_id="task-123",
                )

    expected_name = process_job.job_name_for_lease(lease["lease_id"])
    assert lease["job_object_name"] == expected_name
    assert lease["descendant_ownership"] == f"windows_job_object:{expected_name}"
    assert _windows_job_env.jobs[expected_name]["members"] == {1234}


def test_spawn_reaps_child_when_job_assignment_fails(tmp_path: Path, _windows_job_env: _FakeJobKernel32) -> None:
    _windows_job_env.fail_assign = True
    log_path = tmp_path / "agent.log"
    with _mocked_spawn(tmp_path, log_path):
        with mock.patch.object(ensure_agent.subprocess, "Popen") as popen:
            popen.return_value.pid = 1234
            with mock.patch.object(ensure_agent, "process_snapshot", return_value=_spawn_snapshot(tmp_path)):
                with pytest.raises(RuntimeError, match="could not assign detached child"):
                    ensure_agent.start_detached_python(
                        "127.0.0.1",
                        17665,
                        log_path,
                        lease_path=tmp_path / "lease.json",
                        owner_id="task-123",
                    )

    popen.return_value.terminate.assert_called_once()
    pending = json.loads((tmp_path / "lease.json").read_text(encoding="utf-8"))
    assert pending["state"] == "job_assignment_failed_reaped"


def test_spawn_records_no_job_object_on_non_windows(tmp_path: Path) -> None:
    log_path = tmp_path / "agent.log"
    with _mocked_spawn(tmp_path, log_path):
        with mock.patch.object(ensure_agent.subprocess, "Popen") as popen:
            popen.return_value.pid = 1234
            with mock.patch.object(ensure_agent, "process_snapshot", return_value=_spawn_snapshot(tmp_path)):
                lease = ensure_agent.start_detached_python(
                    "127.0.0.1",
                    17665,
                    log_path,
                    lease_path=tmp_path / "lease.json",
                    owner_id="task-123",
                )

    assert lease["job_object_name"] is None
    assert lease["descendant_ownership"] == "exact_process_tree_from_recorded_root"


def test_cleanup_uses_job_object_atomically_on_windows(
    tmp_path: Path, _windows_job_env: _FakeJobKernel32
) -> None:
    lease = _lease()
    job_name = process_job.job_name_for_lease(lease["lease_id"])
    lease["job_object_name"] = job_name
    _windows_job_env.jobs[job_name] = {"handle": 777, "members": {4321, 4322}}

    with mock.patch.object(ensure_agent, "verify_lease_process", return_value=(True, [], {"pid": 4321})):
        with mock.patch.object(ensure_agent.psutil, "Process") as proc_cls:
            root = mock.Mock()
            root.create_time.return_value = 100.0
            proc_cls.return_value = root
            with mock.patch.object(
                ensure_agent, "process_snapshot_from_process", return_value={"pid": 4321, "create_time": 100.0}
            ):
                with mock.patch.object(ensure_agent, "lease_snapshot_issues", return_value=[]):
                    with mock.patch.object(
                        ensure_agent,
                        "open_stable_process_signal",
                        side_effect=AssertionError("legacy psutil path must not run"),
                    ):
                        with mock.patch.object(
                            ensure_agent,
                            "endpoint_listener_snapshot",
                            return_value={"ok": True, "bound": False, "listeners": [], "error": ""},
                        ):
                            result = ensure_agent.terminate_owned_process_tree(
                                lease,
                                lease_path=tmp_path / "lease.json",
                                host="127.0.0.1",
                                port=17665,
                            )

    assert result["ok"] is True
    assert result["state"] == "cleaned"
    assert ("TerminateJobObject", 777, 1) in _windows_job_env.calls
    receipt = json.loads(Path(result["receipt_path"]).read_text(encoding="utf-8"))
    assert sorted(receipt["terminated_pids"]) == [4321, 4322]
    assert receipt["issues"] == []
    assert receipt["remaining_owned_processes"] == []


def test_cleanup_falls_back_to_legacy_tree_when_job_missing(
    tmp_path: Path, _windows_job_env: _FakeJobKernel32
) -> None:
    child = _FakeOwnedProcess(4322, 101.0)
    root = _FakeOwnedProcess(4321, 100.0, [child])
    lease = _lease()
    lease["job_object_name"] = process_job.job_name_for_lease(lease["lease_id"])

    with mock.patch.object(ensure_agent, "verify_lease_process", return_value=(True, [], {"pid": 4321})):
        with mock.patch.object(ensure_agent.psutil, "Process", return_value=root):
            with mock.patch.object(
                ensure_agent,
                "process_snapshot_from_process",
                return_value={
                    "pid": 4321,
                    "create_time": 100.0,
                    "executable_path": lease["executable_path"],
                    "executable_sha256": lease["executable_sha256"],
                    "command": ensure_agent.launch_command("127.0.0.1", 17665),
                    "command_sha256": lease["process_command_sha256"],
                },
            ):
                with mock.patch.object(ensure_agent, "lease_snapshot_issues", return_value=[]):
                    owned_by_pid = {root.pid: root, child.pid: child}
                    with mock.patch.object(
                        ensure_agent,
                        "open_stable_process_signal",
                        side_effect=lambda pid, _created: _FakeStableProcessSignal(owned_by_pid[pid]),
                    ):
                        with mock.patch.object(
                            ensure_agent,
                            "endpoint_listener_snapshot",
                            return_value={"ok": True, "bound": False, "listeners": [], "error": ""},
                        ):
                            result = ensure_agent.terminate_owned_process_tree(
                                lease,
                                lease_path=tmp_path / "lease.json",
                                host="127.0.0.1",
                                port=17665,
                            )

    assert root.terminated == 1
    assert child.terminated == 1
    assert result["ok"] is False
    assert result["state"] == "cleanup_incomplete"
    assert any(issue.startswith("job_terminate_failed") for issue in result["issues"])
    assert Path(result["receipt_path"]).exists()


def test_cleanup_ignores_ambiguous_job_name(tmp_path: Path, _windows_job_env: _FakeJobKernel32) -> None:
    child = _FakeOwnedProcess(4322, 101.0)
    root = _FakeOwnedProcess(4321, 100.0, [child])
    lease = _lease()
    lease["job_object_name"] = "Local\\someone-elses-job"

    with mock.patch.object(ensure_agent, "verify_lease_process", return_value=(True, [], {"pid": 4321})):
        with mock.patch.object(ensure_agent.psutil, "Process", return_value=root):
            with mock.patch.object(
                ensure_agent,
                "process_snapshot_from_process",
                return_value={
                    "pid": 4321,
                    "create_time": 100.0,
                    "executable_path": lease["executable_path"],
                    "executable_sha256": lease["executable_sha256"],
                    "command": ensure_agent.launch_command("127.0.0.1", 17665),
                    "command_sha256": lease["process_command_sha256"],
                },
            ):
                with mock.patch.object(ensure_agent, "lease_snapshot_issues", return_value=[]):
                    owned_by_pid = {root.pid: root, child.pid: child}
                    with mock.patch.object(
                        ensure_agent,
                        "open_stable_process_signal",
                        side_effect=lambda pid, _created: _FakeStableProcessSignal(owned_by_pid[pid]),
                    ) as stable:
                        with mock.patch.object(
                            ensure_agent,
                            "endpoint_listener_snapshot",
                            return_value={"ok": True, "bound": False, "listeners": [], "error": ""},
                        ):
                            result = ensure_agent.terminate_owned_process_tree(
                                lease,
                                lease_path=tmp_path / "lease.json",
                                host="127.0.0.1",
                                port=17665,
                            )

    assert stable.called
    assert not any(call[0] == "TerminateJobObject" for call in _windows_job_env.calls)
    # Ambiguous job identity must never produce a successful terminal
    # receipt: the legacy sweep runs best-effort, but the receipt keeps
    # the identity drift deterministic.
    assert result["ok"] is False
    assert result["state"] == "cleanup_incomplete"
    assert "job_identity_mismatch" in result["issues"]


def test_cleanup_ignores_job_identity_on_non_windows(tmp_path: Path) -> None:
    child = _FakeOwnedProcess(4322, 101.0)
    root = _FakeOwnedProcess(4321, 100.0, [child])
    lease = _lease()
    lease["job_object_name"] = process_job.job_name_for_lease(lease["lease_id"])

    with mock.patch.object(ensure_agent, "verify_lease_process", return_value=(True, [], {"pid": 4321})):
        with mock.patch.object(ensure_agent.psutil, "Process", return_value=root):
            with mock.patch.object(
                ensure_agent,
                "process_snapshot_from_process",
                return_value={
                    "pid": 4321,
                    "create_time": 100.0,
                    "executable_path": lease["executable_path"],
                    "executable_sha256": lease["executable_sha256"],
                    "command": ensure_agent.launch_command("127.0.0.1", 17665),
                    "command_sha256": lease["process_command_sha256"],
                },
            ):
                with mock.patch.object(ensure_agent, "lease_snapshot_issues", return_value=[]):
                    owned_by_pid = {root.pid: root, child.pid: child}
                    with mock.patch.object(
                        ensure_agent,
                        "open_stable_process_signal",
                        side_effect=lambda pid, _created: _FakeStableProcessSignal(owned_by_pid[pid]),
                    ):
                        with mock.patch.object(
                            ensure_agent,
                            "endpoint_listener_snapshot",
                            return_value={"ok": True, "bound": False, "listeners": [], "error": ""},
                        ):
                            result = ensure_agent.terminate_owned_process_tree(
                                lease,
                                lease_path=tmp_path / "lease.json",
                                host="127.0.0.1",
                                port=17665,
                            )

    assert result["ok"] is True
    assert result["state"] == "cleaned"
    assert root.terminated == 1
    assert child.terminated == 1
