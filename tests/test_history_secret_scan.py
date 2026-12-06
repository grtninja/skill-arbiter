from __future__ import annotations

from pathlib import Path
import pytest
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from history_secret_scan import ScanError, scan  # noqa: E402


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def commit(root: Path, rel: str, content: str, message: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    git(root, "add", rel)
    git(root, "commit", "-m", message)


def test_history_scan_finds_removed_secret_without_printing_it(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init")
    git(repo, "config", "user.email", "test@example.invalid")
    git(repo, "config", "user.name", "test")
    fake = "ghp_ZYXWVUTSRQPONMLKJIHGFEDCBA654321"
    commit(repo, "config.txt", f"token={fake}\n", "add")
    commit(repo, "config.txt", "token=<redacted>\n", "remove")
    payload = scan(repo)
    assert payload["finding_count"] >= 1
    rendered = str(payload)
    assert fake not in rendered
    assert payload["raw_secret_values_in_report"] is False


def test_placeholder_is_ignored(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init")
    git(repo, "config", "user.email", "test@example.invalid")
    git(repo, "config", "user.name", "test")
    commit(repo, "readme.md", "OPENAI_API_KEY=<api-key>\n", "add placeholder")
    payload = scan(repo)
    assert payload["finding_count"] == 0


def test_marker_substring_elsewhere_does_not_hide_real_secret(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init")
    git(repo, "config", "user.email", "test@example.invalid")
    git(repo, "config", "user.name", "test")
    fake = "sk-ABCDEFGHIJKLMNOPQRSTUVWXYZ123456"
    commit(repo, "config.txt", f'latest_token = "{fake}"\n', "add")
    payload = scan(repo)
    assert payload["finding_count"] >= 1
    assert fake not in str(payload)


def test_scanner_fails_closed_on_object_limit(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init")
    git(repo, "config", "user.email", "test@example.invalid")
    git(repo, "config", "user.name", "test")
    commit(repo, "one.txt", "one\n", "one")
    commit(repo, "two.txt", "two\n", "two")
    with pytest.raises(ScanError, match="object limit exceeded"):
        scan(repo, max_objects=1)


def test_scanner_rejects_nonpositive_limits(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init")
    git(repo, "config", "user.email", "test@example.invalid")
    git(repo, "config", "user.name", "test")
    commit(repo, "safe.txt", "safe\n", "safe")
    with pytest.raises(ScanError, match="must be positive"):
        scan(repo, timeout_seconds=0)


def test_hash_bound_known_synthetic_fixture_is_nonblocking(tmp_path: Path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init")
    git(repo, "config", "user.email", "test@example.invalid")
    git(repo, "config", "user.name", "test")
    fake = "ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ123456"
    commit(repo, "fixture.txt", f"token={fake}\n", "fixture")
    import history_secret_scan

    digest = history_secret_scan.hashlib.sha256(fake.encode()).hexdigest()
    monkeypatch.setattr(history_secret_scan, "KNOWN_SYNTHETIC_MATCH_SHA256", {digest})
    payload = scan(repo)
    assert payload["finding_count"] == 0
    assert payload["ignored_known_synthetic_matches"] == 1
