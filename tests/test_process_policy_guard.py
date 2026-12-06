from __future__ import annotations

from pathlib import Path
from unittest import mock

from scripts import process_policy_guard


def test_guard_pass_reports_transient_enforcement_error() -> None:
    with mock.patch.object(
        process_policy_guard,
        "enforce_denied_processes",
        side_effect=RuntimeError("database is locked"),
    ):
        payload, ok = process_policy_guard.run_enforcement_pass(Path("policy.sqlite3"), passes=3, dry_run=False)

    assert ok is False
    assert payload["passes"] == 3
    assert payload["enforcement"]["available"] is False
    assert payload["enforcement"]["error_type"] == "RuntimeError"
    assert payload["status"]["error"] == "database is locked"


def test_guard_pass_skips_full_integrity_check() -> None:
    with mock.patch.object(process_policy_guard, "enforce_denied_processes", return_value={"available": True}):
        with mock.patch.object(process_policy_guard, "status", return_value={"integrity": "skipped"}) as status:
            payload, ok = process_policy_guard.run_enforcement_pass(Path("policy.sqlite3"), passes=1, dry_run=True)

    status.assert_called_once_with(path=Path("policy.sqlite3"), include_integrity=False)
    assert payload["status"]["integrity"] == "skipped"
    assert ok is True


def test_status_write_is_atomic(tmp_path: Path) -> None:
    target = tmp_path / "guard" / "status.json"
    process_policy_guard.atomic_write_json(target, {"state": "running", "passes": 7})

    assert target.read_text(encoding="utf-8").endswith("\n")
    assert '"passes": 7' in target.read_text(encoding="utf-8")
    assert not list(target.parent.glob("*.tmp"))


def test_continuous_guard_rejects_duplicate_instance(tmp_path: Path) -> None:
    log_path = tmp_path / "events.jsonl"
    duplicate = mock.Mock(acquired=False)
    with mock.patch.object(process_policy_guard, "create_guard_control", return_value=duplicate):
        result = process_policy_guard.main(
            [
                "--interval-seconds",
                "1",
                "--heartbeat-seconds",
                "60",
                "--log-file",
                str(log_path),
            ]
        )

    assert result == 0
    assert "duplicate_instance_rejected" in log_path.read_text(encoding="utf-8")
    duplicate.close.assert_not_called()


def test_installer_uses_pythonw_directly_without_shell_parent() -> None:
    installer = (Path(__file__).resolve().parents[1] / "scripts" / "Install-ProcessPolicyGuard.ps1").read_text(
        encoding="utf-8"
    )
    action_line = next(line for line in installer.splitlines() if "New-ScheduledTaskAction" in line)

    assert "-Execute $pythonw" in action_line
    assert 'Execute "powershell.exe"' not in installer
    assert 'Execute "cmd.exe"' not in installer
    assert '"-Command"' not in installer
    assert "action_uses_shell = $false" in installer
    assert "process-policy-guard-events.jsonl" in installer
