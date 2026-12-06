from pathlib import Path
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PRELIGHT = (
    ROOT / "skill-candidates/local-compute-usage/scripts/local_compute_preflight.py"
)
ACCOUNTING = ROOT / "skill-candidates/local-compute-usage/scripts/stack_accounting.py"


def _installed_copy(tmp_path: Path) -> Path:
    scripts = tmp_path / "installed" / "scripts"
    scripts.mkdir(parents=True)
    shutil.copy2(PRELIGHT, scripts / PRELIGHT.name)
    shutil.copy2(ACCOUNTING, scripts / ACCOUNTING.name)
    return scripts / PRELIGHT.name


def test_bundled_accounting_is_byte_identical_to_repo_source():
    assert (
        ACCOUNTING.read_bytes()
        == (ROOT / "skill_arbiter/stack_accounting.py").read_bytes()
    )


def test_copied_installed_layout_help_works_under_isolation(tmp_path):
    script = _installed_copy(tmp_path)
    result = subprocess.run(
        [sys.executable, "-I", str(script), "--help"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )
    assert result.returncode == 0, result.stderr
    assert "Local compute preflight checks" in result.stdout


def test_copied_installed_layout_admits_explicit_lan_without_network(tmp_path):
    script = _installed_copy(tmp_path)
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            str(script),
            "--workspace-root",
            str(tmp_path),
            "--url",
            "http://192.168.1.114:18789/health",
            "--allow-host",
            "192.168.1.114",
            "--no-require-vscode",
            "--no-probe-http",
            "--no-strict-hardware",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )
    assert result.returncode == 0, result.stderr
    assert "local-compute-preflight: passed" in result.stdout
