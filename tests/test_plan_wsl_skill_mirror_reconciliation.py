from __future__ import annotations

import json
import hashlib
import os
from pathlib import Path
from unittest import mock

import pytest

from scripts import plan_wsl_skill_mirror_reconciliation as planner


def write_skill(root: Path, name: str, body: str) -> Path:
    skill = root / name
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(body, encoding="utf-8")
    return skill


def test_candidate_plan_reports_missing_wsl_skill_without_mutating(tmp_path: Path) -> None:
    windows_root = tmp_path / "windows" / "skills"
    wsl_root = tmp_path / "wsl" / "skills"
    write_skill(windows_root, "example-skill", "windows skill\n")
    wsl_root.mkdir(parents=True)

    plan = planner.build_candidate_plan(windows_skills_root=windows_root, wsl_skills_root=wsl_root)

    assert plan["ok"] is False
    assert plan["mode"] == "candidate_only_no_apply"
    assert plan["approval_required"] is True
    assert len(plan["actions"]) == 1
    action = plan["actions"][0]
    assert action["skill"] == "example-skill"
    assert action["action"] == "copy_windows_to_wsl_candidate"
    assert action["source"] == str(windows_root / "example-skill")
    assert action["destination"] == str(wsl_root / "example-skill")
    assert action["reason"] == "skill exists in Windows skills root but not WSL skills root"
    assert action["mutates"] is False
    skill_bytes = (windows_root / "example-skill" / "SKILL.md").read_bytes()
    assert action["source_digest"]["files"] == 1
    assert action["source_digest"]["bytes"] == len(skill_bytes)
    assert action["copy_manifest"] == [
        {
            "relative_path": "SKILL.md",
            "sha256": hashlib.sha256(skill_bytes).hexdigest(),
            "bytes": len(skill_bytes),
        }
    ]
    assert not (wsl_root / "example-skill").exists()


def test_candidate_plan_requires_review_for_content_diff(tmp_path: Path) -> None:
    windows_root = tmp_path / "windows" / "skills"
    wsl_root = tmp_path / "wsl" / "skills"
    windows_skill = write_skill(windows_root, "shared-skill", "windows body\n")
    wsl_skill = write_skill(wsl_root, "shared-skill", "wsl body\n")
    (windows_skill / "windows-only.md").write_text("windows only\n", encoding="utf-8")
    (wsl_skill / "wsl-only.md").write_text("wsl only\n", encoding="utf-8")
    (windows_skill / "same.md").write_text("same\n", encoding="utf-8")
    (wsl_skill / "same.md").write_text("same\n", encoding="utf-8")

    plan = planner.build_candidate_plan(windows_skills_root=windows_root, wsl_skills_root=wsl_root)

    assert plan["ok"] is False
    assert plan["comparison"]["content_diff_count"] == 1
    assert plan["actions"][0]["skill"] == "shared-skill"
    assert plan["actions"][0]["action"] == "manual_diff_review_required"
    assert plan["actions"][0]["mutates"] is False
    file_diffs = plan["actions"][0]["file_diffs"]
    assert [row["relative_path"] for row in file_diffs["windows_only"]] == ["windows-only.md"]
    assert [row["relative_path"] for row in file_diffs["wsl_only"]] == ["wsl-only.md"]
    assert [row["relative_path"] for row in file_diffs["changed"]] == ["SKILL.md"]
    assert file_diffs["same_count"] == 1
    assert "windows body" not in json.dumps(plan)
    assert "wsl body" not in json.dumps(plan)


def test_markdown_summarizes_file_level_evidence(tmp_path: Path) -> None:
    windows_root = tmp_path / "windows" / "skills"
    wsl_root = tmp_path / "wsl" / "skills"
    write_skill(windows_root, "example-skill", "windows skill\n")
    write_skill(windows_root, "shared-skill", "windows body\n")
    write_skill(wsl_root, "shared-skill", "wsl body\n")

    markdown = planner.build_markdown(
        planner.build_candidate_plan(windows_skills_root=windows_root, wsl_skills_root=wsl_root)
    )

    assert "## File-level evidence" in markdown
    assert "copy manifest" in markdown
    assert "diff manifest" in markdown
    assert "source sha256" in markdown


def test_candidate_plan_records_symlink_without_following_target(tmp_path: Path) -> None:
    windows_root = tmp_path / "windows" / "skills"
    wsl_root = tmp_path / "wsl" / "skills"
    windows_skill = write_skill(windows_root, "example-skill", "windows skill\n")
    outside = tmp_path / "outside-secret.txt"
    outside.write_text("outside target bytes must not be hashed\n", encoding="utf-8")
    try:
        os.symlink(outside, windows_skill / "outside-link.txt")
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"symlink creation is unavailable on this host: {exc}")
    wsl_root.mkdir(parents=True)

    plan = planner.build_candidate_plan(windows_skills_root=windows_root, wsl_skills_root=wsl_root)

    manifest = {row["relative_path"]: row for row in plan["actions"][0]["copy_manifest"]}
    symlink_row = manifest["outside-link.txt"]
    assert symlink_row["kind"] == "symlink"
    assert symlink_row["sha256"] != hashlib.sha256(outside.read_bytes()).hexdigest()
    assert "outside target bytes" not in json.dumps(plan)


def test_candidate_plan_records_symlink_directory_without_walking_target(tmp_path: Path) -> None:
    windows_root = tmp_path / "windows" / "skills"
    wsl_root = tmp_path / "wsl" / "skills"
    windows_skill = write_skill(windows_root, "example-skill", "windows skill\n")
    outside_dir = tmp_path / "outside-dir"
    outside_dir.mkdir()
    (outside_dir / "nested-secret.txt").write_text("nested target bytes must not be hashed\n", encoding="utf-8")
    try:
        os.symlink(outside_dir, windows_skill / "outside-dir-link", target_is_directory=True)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"directory symlink creation is unavailable on this host: {exc}")
    wsl_root.mkdir(parents=True)

    plan = planner.build_candidate_plan(windows_skills_root=windows_root, wsl_skills_root=wsl_root)

    manifest = {row["relative_path"]: row for row in plan["actions"][0]["copy_manifest"]}
    symlink_row = manifest["outside-dir-link"]
    assert symlink_row["kind"] == "symlink"
    assert "outside-dir-link/nested-secret.txt" not in manifest
    assert "nested target bytes" not in json.dumps(plan)


def test_candidate_plan_can_scope_to_included_skills(tmp_path: Path) -> None:
    windows_root = tmp_path / "windows" / "skills"
    wsl_root = tmp_path / "wsl" / "skills"
    write_skill(windows_root, "included-skill", "windows body\n")
    write_skill(windows_root, "ignored-skill", "windows body\n")
    wsl_root.mkdir(parents=True)

    plan = planner.build_candidate_plan(
        windows_skills_root=windows_root,
        wsl_skills_root=wsl_root,
        include_skills=["included-skill"],
    )

    assert [action["skill"] for action in plan["actions"]] == ["included-skill"]
    assert plan["comparison"]["include_skills"] == ["included-skill"]


def test_candidate_plan_includes_system_skill_bundle_for_review(tmp_path: Path) -> None:
    windows_root = tmp_path / "windows" / "skills"
    wsl_root = tmp_path / "wsl" / "skills"
    write_skill(windows_root, ".system", "windows system bundle\n")
    write_skill(wsl_root, ".system", "wsl system bundle\n")

    plan = planner.build_candidate_plan(windows_skills_root=windows_root, wsl_skills_root=wsl_root)

    assert plan["comparison"]["content_diff_count"] == 1
    assert plan["actions"][0]["skill"] == ".system"
    assert plan["actions"][0]["action"] == "manual_diff_review_required"


def test_cli_writes_json_and_markdown_without_apply(tmp_path: Path, capsys) -> None:
    windows_root = tmp_path / "windows" / "skills"
    wsl_root = tmp_path / "wsl" / "skills"
    write_skill(windows_root, "example-skill", "windows skill\n")
    wsl_root.mkdir(parents=True)
    json_out = tmp_path / "plan.json"
    md_out = tmp_path / "plan.md"

    with mock.patch.object(
        planner,
        "parse_args",
        return_value=mock.Mock(
            windows_skills_root=windows_root,
            wsl_skills_root=wsl_root,
            include_skill=[],
            json_out=json_out,
            md_out=md_out,
            fail_on_drift=False,
        ),
    ):
        result = planner.main()

    assert result == 0
    assert json.loads(json_out.read_text(encoding="utf-8"))["approval_required"] is True
    assert "candidate_only_no_apply" in md_out.read_text(encoding="utf-8")
    assert "example-skill" in capsys.readouterr().out
    assert not (wsl_root / "example-skill").exists()


def test_cli_can_fail_on_drift_without_apply(tmp_path: Path) -> None:
    windows_root = tmp_path / "windows" / "skills"
    wsl_root = tmp_path / "wsl" / "skills"
    write_skill(windows_root, "example-skill", "windows skill\n")
    wsl_root.mkdir(parents=True)

    with mock.patch.object(
        planner,
        "parse_args",
        return_value=mock.Mock(
            windows_skills_root=windows_root,
            wsl_skills_root=wsl_root,
            include_skill=[],
            json_out=None,
            md_out=None,
            fail_on_drift=True,
        ),
    ):
        result = planner.main()

    assert result == 1
    assert not (wsl_root / "example-skill").exists()
