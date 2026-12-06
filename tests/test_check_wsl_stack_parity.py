from __future__ import annotations

from pathlib import Path
import subprocess
from types import SimpleNamespace
from unittest import mock

from scripts import check_wsl_stack_parity


def test_default_pc_control_root_is_real_repo_path() -> None:
    assert check_wsl_stack_parity.DEFAULT_PC_CONTROL_ROOT == check_wsl_stack_parity.host_path(
        "/mnt/g/GitHub/" + "-".join(("Starframe", "PC", "Control"))
    )


def test_host_path_translates_wsl_mount_for_windows_python() -> None:
    repo_name = "-".join(("Starframe", "PC", "Control"))
    with mock.patch.object(check_wsl_stack_parity.os, "name", "nt"):
        assert check_wsl_stack_parity.host_path(f"/mnt/g/GitHub/{repo_name}") == Path(
            f"G:/GitHub/{repo_name}"
        )


def test_wsl_path_translates_windows_drive_path() -> None:
    repo_name = "-".join(("Starframe", "PC", "Control"))
    assert check_wsl_stack_parity.wsl_path(f"G:/GitHub/{repo_name}") == f"/mnt/g/GitHub/{repo_name}"
    assert check_wsl_stack_parity.wsl_path(f"G:\\GitHub\\{repo_name}") == f"/mnt/g/GitHub/{repo_name}"


def test_build_parity_summary_uses_pc_control_auditor() -> None:
    fake_auditor = SimpleNamespace(
        build_tooling_audit=lambda repo_root: {
            "ok": False,
            "generated_at": "2026-04-29T00:00:00Z",
            "skills": {
                "ok": False,
                "all_skill_parity": {
                    "ok": False,
                    "content_diff_count": 2,
                    "missing_in_wsl": ["example-missing"],
                    "missing_in_windows": [],
                },
                "required": [
                    {"name": "skill-hub", "ok": True},
                    {"name": "usage-watcher", "ok": False},
                ],
            },
            "plugins": {
                "ok": True,
                "required": [
                    {"name": "github", "ok": True},
                ],
            },
            "repo_tools": {"ok": True},
            "warnings": [{"kind": "skill_portability_note"}],
        }
    )

    with mock.patch.object(check_wsl_stack_parity, "_load_pc_control_auditor", return_value=fake_auditor):
        summary = check_wsl_stack_parity.build_parity_summary(use_wsl_probe=False)

    assert summary["ok"] is False
    assert summary["skills_ok"] is False
    assert summary["all_skill_parity_ok"] is False
    assert summary["all_skill_content_diff_count"] == 2
    assert summary["all_skill_missing_in_wsl_count"] == 1
    assert summary["all_skill_missing_in_windows_count"] == 0
    assert summary["plugins_ok"] is True
    assert summary["repo_tools_ok"] is True
    assert summary["failed_skills"] == ["usage-watcher"]
    assert summary["failed_plugins"] == []
    assert summary["warning_count"] == 1


def test_windows_host_uses_wsl_auditor_for_real_wsl_roots() -> None:
    repo_name = "-".join(("Starframe", "PC", "Control"))
    payload = {
        "ok": False,
        "generated_at": "2026-06-01T00:00:00Z",
        "skills": {
            "ok": True,
            "all_skill_parity": {
                "ok": False,
                "content_diff_count": 9,
                "missing_in_wsl": ["skill-a"],
                "missing_in_windows": [],
            },
            "required": [{"name": "skill-hub", "ok": True}],
        },
        "plugins": {
            "ok": True,
            "required": [{"name": "github", "ok": True}],
        },
        "repo_tools": {"ok": True},
        "warnings": [],
    }

    audit_result = subprocess.CompletedProcess(
        args=["wsl.exe"],
        returncode=1,
        stdout="tooling_audit_ok: false\n",
        stderr="",
    )
    cat_result = subprocess.CompletedProcess(
        args=["wsl.exe"],
        returncode=0,
        stdout=check_wsl_stack_parity.json.dumps(payload),
        stderr="",
    )
    cleanup_result = subprocess.CompletedProcess(args=["wsl.exe"], returncode=0, stdout="", stderr="")

    with mock.patch.object(check_wsl_stack_parity.os, "name", "nt"):
        with mock.patch.object(
            check_wsl_stack_parity.subprocess,
            "run",
            side_effect=[audit_result, cat_result, cleanup_result],
        ) as run:
            summary = check_wsl_stack_parity.build_parity_summary(Path(f"G:/GitHub/{repo_name}"))

    assert run.call_args_list[0].args[0][0] == "wsl.exe"
    assert f"/mnt/g/GitHub/{repo_name}/scripts/audit_codex_tooling_wsl_compatibility.py" in run.call_args_list[0].args[0]
    assert run.call_args_list[2].args[0][:3] == ["wsl.exe", "rm", "-f"]
    assert summary["probe_host"] == "wsl.exe"
    assert summary["auditor_exit_code"] == 1
    assert summary["skills_ok"] is True
    assert summary["plugins_ok"] is True
    assert summary["repo_tools_ok"] is True
    assert summary["all_skill_parity_ok"] is False
    assert summary["all_skill_content_diff_count"] == 9
    assert summary["failed_skills"] == []
    assert summary["failed_plugins"] == []


def test_missing_pc_control_auditor_returns_structured_cli_failure(capsys, tmp_path: Path) -> None:
    with mock.patch.object(
        check_wsl_stack_parity.sys,
        "argv",
        ["check_wsl_stack_parity.py", "--pc-control-root", str(tmp_path), "--host-audit", "--json"],
    ):
        result = check_wsl_stack_parity.main()

    captured = capsys.readouterr()
    assert result == 1
    assert '"ok": false' in captured.out
    assert "FileNotFoundError" in captured.out
    assert "audit_codex_tooling_wsl_compatibility.py" in captured.out


def test_unexpected_auditor_error_returns_structured_cli_failure(capsys, tmp_path: Path) -> None:
    fake_auditor = SimpleNamespace(build_tooling_audit=mock.Mock(side_effect=ValueError("bad payload")))

    with mock.patch.object(check_wsl_stack_parity, "_load_pc_control_auditor", return_value=fake_auditor):
        with mock.patch.object(
            check_wsl_stack_parity.sys,
            "argv",
            ["check_wsl_stack_parity.py", "--pc-control-root", str(tmp_path), "--host-audit", "--json"],
        ):
            result = check_wsl_stack_parity.main()

    captured = capsys.readouterr()
    assert result == 1
    assert '"ok": false' in captured.out
    assert "ValueError" in captured.out
    assert "bad payload" in captured.out
