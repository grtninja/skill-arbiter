from __future__ import annotations

import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


def run_arbitrator(dest: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "scripts/arbitrate_skills.py",
            "blocked-skill",
            "--dest",
            str(dest),
            "--repo",
            "file:///definitely/missing/skill-source.git",
            "--window",
            "1",
            "--baseline-window",
            "1",
            "--dry-run",
        ],
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def test_blacklisted_skill_does_not_require_repo_clone(tmp_path: Path) -> None:
    dest = tmp_path / "skills"
    dest.mkdir()
    (dest / ".blacklist.local").write_text("blocked-skill\n", encoding="utf-8")

    result = run_arbitrator(dest)

    assert result.returncode == 0, result.stderr
    assert "blocked-skill,false,0,false,deleted,already blacklisted" in result.stdout
    assert "fatal:" not in result.stderr.lower()


def test_blacklist_wins_over_immutable_before_repo_clone(tmp_path: Path) -> None:
    dest = tmp_path / "skills"
    dest.mkdir()
    (dest / ".blacklist.local").write_text("blocked-skill\n", encoding="utf-8")
    (dest / ".immutable.local").write_text("blocked-skill\n", encoding="utf-8")

    result = run_arbitrator(dest)

    assert result.returncode == 0, result.stderr
    assert "ignored 1 immutable entries that are blacklisted" in result.stderr
    assert "blocked-skill,false,0,false,deleted,already blacklisted" in result.stdout
    assert "fatal:" not in result.stderr.lower()
