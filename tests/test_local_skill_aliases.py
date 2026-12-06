from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import skill_arbiter.local_skill_aliases as aliases
from skill_arbiter.local_skill_aliases import (
    REGISTRY_SCHEMA,
    build_overrides,
    validate_local_skill_aliases,
)


def _write_skill(root: Path, relative: str, name: str, display: str) -> tuple[Path, Path]:
    folder = root / relative
    (folder / "agents").mkdir(parents=True, exist_ok=True)
    skill = folder / "SKILL.md"
    agent = folder / "agents" / "openai.yaml"
    skill.write_text(
        f"---\nname: {name}\ndescription: Test skill {name}.\n---\n\n# {display}\n",
        encoding="utf-8",
    )
    agent.write_text(f'interface:\n  display_name: "{display}"\n', encoding="utf-8")
    return skill, agent


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tree_manifest(folder: Path) -> list[dict[str, str]]:
    return [
        {"path": path.relative_to(folder).as_posix(), "sha256": _sha(path)}
        for path in sorted(folder.rglob("*"))
        if path.is_file() and not path.is_symlink()
    ]


def _fixture(tmp_path: Path) -> tuple[Path, Path]:
    root = tmp_path / "skills"
    system_skill, system_agent = _write_skill(root, ".system/demo", "demo", "Demo")
    local_skill, local_agent = _write_skill(
        root, "starframe-demo-overlay", "starframe-demo-overlay", "STARFRAME Demo Overlay"
    )
    mirror_a, _ = _write_skill(root, "bundle/demo-mirror", "demo-mirror", "Mirror")
    mirror_b, _ = _write_skill(root, "demo-mirror-compat", "demo-mirror", "Mirror")
    mirror_b.write_bytes(mirror_a.read_bytes())
    registry = tmp_path / "registry.json"
    registry.write_text(
        json.dumps(
            {
                "schema": REGISTRY_SCHEMA,
                "namespaced_local_overlays": [
                    {
                        "id": "demo-overlay",
                        "canonical_name": "demo",
                        "local_alias": "starframe-demo-overlay",
                        "local_folder": "starframe-demo-overlay",
                        "system_skill_path": ".system/demo/SKILL.md",
                        "system_skill_sha256": _sha(system_skill),
                        "system_agent_path": ".system/demo/agents/openai.yaml",
                        "system_agent_sha256": _sha(system_agent),
                        "local_skill_path": "starframe-demo-overlay/SKILL.md",
                        "local_skill_sha256": _sha(local_skill),
                        "local_agent_path": "starframe-demo-overlay/agents/openai.yaml",
                        "local_agent_sha256": _sha(local_agent),
                        "local_display_name": "STARFRAME Demo Overlay",
                        "preserve_complete_local_tree": True,
                        "local_tree_manifest": _tree_manifest(local_skill.parent),
                    }
                ],
                "accepted_identical_duplicates": [
                    {
                        "name": "demo-mirror",
                        "skill_paths": [
                            "bundle/demo-mirror/SKILL.md",
                            "demo-mirror-compat/SKILL.md",
                        ],
                        "skill_sha256": _sha(mirror_a),
                    }
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return root, registry


def test_namespaced_overlay_and_registered_identical_mirror_pass(tmp_path: Path) -> None:
    root, registry = _fixture(tmp_path)
    report = validate_local_skill_aliases(skills_root=root, registry_path=registry)
    assert report["passed"] is True
    assert report["summary"]["registered_namespaced_overlays"] == 1
    assert report["summary"]["accepted_identical_duplicate_groups"] == 1
    assert report["summary"]["duplicate_name_groups"] == 1


def test_unregistered_duplicate_fails_closed(tmp_path: Path) -> None:
    root, registry = _fixture(tmp_path)
    extra, _ = _write_skill(root, "unexpected", "demo", "Unexpected Demo")
    assert extra.is_file()
    report = validate_local_skill_aliases(skills_root=root, registry_path=registry)
    assert report["passed"] is False
    assert any(row["code"] == "unregistered_duplicate_skill_name" for row in report["findings"])


def test_hash_drift_requires_registry_refresh(tmp_path: Path) -> None:
    root, registry = _fixture(tmp_path)
    local = root / "starframe-demo-overlay" / "SKILL.md"
    local.write_text(local.read_text(encoding="utf-8") + "\nDrift\n", encoding="utf-8")
    report = validate_local_skill_aliases(skills_root=root, registry_path=registry)
    assert report["passed"] is False
    assert any(row["code"] == "registered_file_hash_drift" for row in report["findings"])


def test_candidate_override_validates_without_mutating_live_file(tmp_path: Path) -> None:
    root, registry = _fixture(tmp_path)
    live_folder = root / "starframe-demo-overlay"
    original = (live_folder / "SKILL.md").read_text(encoding="utf-8")
    legacy_folder = root / "demo"
    legacy_folder.mkdir()
    live = legacy_folder / "SKILL.md"
    live.write_text(original.replace("starframe-demo-overlay", "demo"), encoding="utf-8")
    (live_folder / "SKILL.md").unlink()
    candidate = tmp_path / "candidate-skill.md"
    candidate.write_text(original, encoding="utf-8")
    overrides = build_overrides(root, [f"starframe-demo-overlay/SKILL.md={candidate}"])
    report = validate_local_skill_aliases(
        skills_root=root,
        registry_path=registry,
        overrides=overrides,
        excluded_paths={live},
    )
    assert report["passed"] is True
    assert "name: demo\n" in live.read_text(encoding="utf-8")


def test_display_name_mismatch_fails(tmp_path: Path) -> None:
    root, registry = _fixture(tmp_path)
    agent = root / "starframe-demo-overlay" / "agents" / "openai.yaml"
    agent.write_text('interface:\n  display_name: "Ambiguous Demo"\n', encoding="utf-8")
    payload = json.loads(registry.read_text(encoding="utf-8"))
    payload["namespaced_local_overlays"][0]["local_agent_sha256"] = _sha(agent)
    registry.write_text(json.dumps(payload), encoding="utf-8")
    report = validate_local_skill_aliases(skills_root=root, registry_path=registry)
    assert report["passed"] is False
    assert any(row["code"] == "local_alias_display_name_mismatch" for row in report["findings"])


def test_override_path_escape_is_rejected(tmp_path: Path) -> None:
    root, _ = _fixture(tmp_path)
    outside = tmp_path / "outside.md"
    outside.write_text("x", encoding="utf-8")
    try:
        build_overrides(root, [f"../outside.md={outside}"])
    except ValueError as exc:
        assert "relative" in str(exc) or "escapes" in str(exc)
    else:
        raise AssertionError("path escape should fail")


def test_complete_overlay_tree_detects_dropped_modified_and_unregistered_files(tmp_path: Path) -> None:
    root, registry = _fixture(tmp_path)
    overlay = root / "starframe-demo-overlay"
    script = overlay / "scripts" / "run.py"
    reference = overlay / "references" / "guide.md"
    asset = overlay / "assets" / "icon.bin"
    for path, content in ((script, b"print('ok')\n"), (reference, b"guide\n"), (asset, b"asset")):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    payload = json.loads(registry.read_text(encoding="utf-8"))
    payload["namespaced_local_overlays"][0]["local_tree_manifest"] = _tree_manifest(overlay)
    registry.write_text(json.dumps(payload), encoding="utf-8")
    assert validate_local_skill_aliases(skills_root=root, registry_path=registry)["passed"] is True

    script.unlink()
    dropped_script = validate_local_skill_aliases(skills_root=root, registry_path=registry)
    assert any(row["code"] == "local_tree_registered_file_missing" and row["path"] == "scripts/run.py" for row in dropped_script["findings"])
    script.write_bytes(b"print('ok')\n")

    reference.unlink()
    dropped_reference = validate_local_skill_aliases(skills_root=root, registry_path=registry)
    assert any(row["code"] == "local_tree_registered_file_missing" and row["path"] == "references/guide.md" for row in dropped_reference["findings"])
    reference.write_bytes(b"guide\n")

    asset.write_bytes(b"changed")
    modified_asset = validate_local_skill_aliases(skills_root=root, registry_path=registry)
    assert any(row["code"] == "local_tree_file_hash_drift" and row["path"] == "assets/icon.bin" for row in modified_asset["findings"])


def test_complete_overlay_tree_rejects_unexpected_symlink(tmp_path: Path, monkeypatch) -> None:
    root, registry = _fixture(tmp_path)
    overlay = root / "starframe-demo-overlay"
    link = overlay / "unexpected-link"
    walked = list(os.walk(overlay, followlinks=False))
    walked[0][1].append(link.name)
    original_is_symlink = Path.is_symlink
    monkeypatch.setattr(aliases.os, "walk", lambda *_args, **_kwargs: iter(walked))
    monkeypatch.setattr(Path, "is_symlink", lambda path: path == link or original_is_symlink(path))
    report = validate_local_skill_aliases(skills_root=root, registry_path=registry)
    assert report["passed"] is False
    assert any(row["code"] == "local_tree_symlink_forbidden" for row in report["findings"])


def test_complete_overlay_tree_rejects_file_omitted_from_manifest(tmp_path: Path) -> None:
    root, registry = _fixture(tmp_path)
    unexpected = root / "starframe-demo-overlay" / "references" / "omitted.md"
    unexpected.parent.mkdir(parents=True)
    unexpected.write_text("not registered", encoding="utf-8")
    report = validate_local_skill_aliases(skills_root=root, registry_path=registry)
    assert report["passed"] is False
    assert any(row["code"] == "local_tree_unregistered_file" and row["path"] == "references/omitted.md" for row in report["findings"])
