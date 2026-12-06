from __future__ import annotations

import sys
from pathlib import Path
import subprocess

from scripts import arbitrate_skills


def test_rg_probe_uses_hidden_powershell(monkeypatch) -> None:
    calls: list[list[str]] = []

    def fake_run(cmd: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout="0\n", stderr="")

    monkeypatch.setattr(arbitrate_skills, "run", fake_run)
    assert arbitrate_skills.rg_count_windows() == 0
    assert calls
    assert calls[0][0] == "powershell.exe"
    assert calls[0][1:4] == ["-NoProfile", "-WindowStyle", "Hidden"]


def test_personal_lockdown_can_preserve_attached_rg_processes(
    tmp_path: Path,
    monkeypatch,
) -> None:
    source = tmp_path / "skill-candidates"
    candidate = source / "test-overlay"
    candidate.mkdir(parents=True)
    (candidate / "SKILL.md").write_text(
        "---\nname: test-overlay\ndescription: Test overlay.\n---\n",
        encoding="utf-8",
    )
    dest = tmp_path / "skills"
    dest.mkdir()

    def unexpected_kill() -> None:
        raise AssertionError("attached rg.exe processes must be preserved")

    monkeypatch.setattr(arbitrate_skills, "kill_rg_windows", unexpected_kill)
    monkeypatch.setattr(arbitrate_skills, "sample_counter", lambda _window: [0])
    monkeypatch.setattr(arbitrate_skills, "scan_skill_dir_content", lambda _path: [])
    monkeypatch.setattr(arbitrate_skills, "scan_skill_tree", lambda _path, _root: [])
    monkeypatch.setattr(arbitrate_skills, "is_repo_owned_source_dir", lambda _path: True)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "arbitrate_skills.py",
            "test-overlay",
            "--source-dir",
            str(source),
            "--dest",
            str(dest),
            "--personal-lockdown",
            "--preserve-existing-rg",
            "--window",
            "1",
            "--baseline-window",
            "1",
        ],
    )

    assert arbitrate_skills.main() == 0
    assert (dest / "test-overlay" / "SKILL.md").is_file()
    assert "test-overlay" in (dest / ".whitelist.local").read_text(encoding="utf-8")
    assert "test-overlay" in (dest / ".immutable.local").read_text(encoding="utf-8")
