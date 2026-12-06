from __future__ import annotations

from pathlib import Path, PureWindowsPath

from skill_arbiter.meta_harness_policy import scan_candidate_meta_harness


def _scan_local_compute(tmp_path: Path, text: str):
    skill = tmp_path / "local-compute-usage"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(text, encoding="utf-8")
    return scan_candidate_meta_harness(tmp_path)


def _codes(findings) -> set[str]:
    return {finding.code for finding in findings}


def test_profile_scoped_cybertron_repo_root_is_accepted(tmp_path: Path) -> None:
    findings = _scan_local_compute(
        tmp_path,
        "Cybertron repo work uses $env:USERPROFILE\\Documents\\Github.\n",
    )
    assert "legacy_repo_root_alias" not in _codes(findings)
    assert "canonical_root_contract_missing" not in _codes(findings)


def test_soundwave_canonical_root_and_generic_placeholder_remain_accepted(
    tmp_path: Path,
) -> None:
    assert "canonical_root_contract_missing" not in _codes(
        _scan_local_compute(tmp_path / "soundwave", "Soundwave repo root G:\\GitHub.\n")
    )
    assert "canonical_root_contract_missing" not in _codes(
        _scan_local_compute(
            tmp_path / "generic", "Active profile repository root: <repo-root>.\n"
        )
    )


def test_unqualified_wrong_root_is_still_flagged_even_with_distant_host_word(
    tmp_path: Path,
) -> None:
    synthetic_root = PureWindowsPath(
        "C:/", "Users", "example-user", "Documents", "GitHub", "repo"
    )
    text = f"Cybertron is documented in another section.\n\n\n\n\nRepo root: {synthetic_root}\n"
    codes = _codes(_scan_local_compute(tmp_path, text))
    assert "legacy_repo_root_alias" in codes
    assert "canonical_root_contract_missing" in codes


def test_nearby_valid_profile_does_not_authorize_a_different_users_root(tmp_path):
    synthetic_root = PureWindowsPath(
        "C:/", "Users", "example-user", "Documents", "GitHub", "repo"
    )
    text = (
        "Cybertron root: $env:USERPROFILE\\Documents\\Github.\n"
        f"Unqualified root: {synthetic_root}\n"
    )
    codes = _codes(_scan_local_compute(tmp_path, text))
    assert "legacy_repo_root_alias" in codes
