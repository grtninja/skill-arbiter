from __future__ import annotations

from pathlib import Path
import shutil

from skill_arbiter.candidate_parity import audit_candidate_live_parity


def _skill(root: Path, name: str, *, description: str = "Test skill.", agents: bool = True) -> Path:
    folder = root / name
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {description}\n---\n\n# {name}\n",
        encoding="utf-8",
    )
    if agents:
        (folder / "agents").mkdir()
        (folder / "agents" / "openai.yaml").write_text(
            "interface:\n  display_name: Test\n  short_description: Test\n",
            encoding="utf-8",
        )
    return folder


def test_parity_classifies_admitted_match(tmp_path: Path) -> None:
    candidates = tmp_path / "candidates"
    live = tmp_path / "live"
    source = _skill(candidates, "demo")
    shutil.copytree(source, live / "demo")
    (live / ".whitelist.local").write_text("demo\n", encoding="utf-8")
    (live / ".immutable.local").write_text("demo\n", encoding="utf-8")
    payload = audit_candidate_live_parity(candidate_root=candidates, live_root=live)
    row = payload["candidates"][0]
    assert row["status"] == "installed_admitted"
    assert row["tree_hash_match"] is True
    assert row["source_stage"] == "repo_candidate_authoring_source"
    assert row["deployment_state"] == "installed"
    assert row["admission_state"] == "admitted"
    assert row["lifecycle_semantic_conflicts"] == []


def test_parity_classifies_missing_and_drift(tmp_path: Path) -> None:
    candidates = tmp_path / "candidates"
    live = tmp_path / "live"
    live.mkdir()
    source = _skill(candidates, "drift")
    _skill(candidates, "missing")
    shutil.copytree(source, live / "drift")
    (live / "drift" / "SKILL.md").write_text(
        "---\nname: drift\ndescription: changed\n---\n", encoding="utf-8"
    )
    (live / ".whitelist.local").write_text("drift\n", encoding="utf-8")
    (live / ".immutable.local").write_text("drift\n", encoding="utf-8")
    payload = audit_candidate_live_parity(candidate_root=candidates, live_root=live)
    statuses = {row["name"]: row["status"] for row in payload["candidates"]}
    assert statuses == {"drift": "installed_drift_admitted", "missing": "not_installed"}


def test_parity_flags_folder_name_mismatch_and_additive_metadata(tmp_path: Path) -> None:
    candidates = tmp_path / "candidates"
    live = tmp_path / "live"
    live.mkdir()
    folder = candidates / "wrong-folder"
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text(
        "---\nname: correct-name\ndescription: Test.\nauthor: source\n---\n",
        encoding="utf-8",
    )
    payload = audit_candidate_live_parity(candidate_root=candidates, live_root=live)
    row = payload["candidates"][0]
    assert row["status"] == "broken_candidate"
    assert row["candidate_extra_frontmatter_keys"] == ["author"]
    assert "candidate_folder_name_mismatch" in row["candidate_errors"]


def test_parity_reports_live_only_entrypoints(tmp_path: Path) -> None:
    candidates = tmp_path / "candidates"
    live = tmp_path / "live"
    candidates.mkdir()
    _skill(live, "upstream-only")
    payload = audit_candidate_live_parity(candidate_root=candidates, live_root=live)
    assert payload["summary"]["live_only_entrypoints"] == 1
    assert payload["live_skills"][0]["repo_candidate_present"] is False



def test_parity_flags_installed_admitted_skill_that_still_claims_unadmitted(tmp_path: Path) -> None:
    candidates = tmp_path / "candidates"
    live = tmp_path / "live"
    source = _skill(candidates, "demo")
    skill_path = source / "SKILL.md"
    skill_path.write_text(
        skill_path.read_text(encoding="utf-8")
        + "\nThis skill is a **candidate**. It must be audited and admitted before use.\n",
        encoding="utf-8",
    )
    shutil.copytree(source, live / "demo")
    (live / ".whitelist.local").write_text("demo\n", encoding="utf-8")
    (live / ".immutable.local").write_text("demo\n", encoding="utf-8")

    payload = audit_candidate_live_parity(candidate_root=candidates, live_root=live)
    row = payload["candidates"][0]

    assert row["status"] == "installed_admitted"
    assert row["source_stage"] == "repo_candidate_authoring_source"
    assert row["deployment_state"] == "installed"
    assert row["admission_state"] == "admitted"
    assert row["lifecycle_semantic_claims"] == ["declares_candidate_requires_admission"]
    assert row["lifecycle_semantic_conflicts"] == [
        "installed_admitted_but_declares_candidate_requires_admission"
    ]
    assert payload["summary"]["lifecycle_semantic_conflicts"] == 1


def test_candidate_source_stage_is_not_itself_an_installation_conflict(tmp_path: Path) -> None:
    candidates = tmp_path / "candidates"
    live = tmp_path / "live"
    source = _skill(
        candidates,
        "demo",
        description="Candidate authoring source for an installed skill.",
    )
    shutil.copytree(source, live / "demo")
    (live / ".whitelist.local").write_text("demo\n", encoding="utf-8")
    (live / ".immutable.local").write_text("demo\n", encoding="utf-8")

    payload = audit_candidate_live_parity(candidate_root=candidates, live_root=live)
    row = payload["candidates"][0]

    assert row["source_stage"] == "repo_candidate_authoring_source"
    assert row["deployment_state"] == "installed"
    assert row["admission_state"] == "admitted"
    assert row["lifecycle_semantic_conflicts"] == []
