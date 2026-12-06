from __future__ import annotations

import json
from pathlib import Path

from skill_arbiter.plugin_overlays import validate_overlay_registry


def _write_skill(root: Path, name: str, exposed_name: str) -> None:
    skill = root / name
    (skill / "agents").mkdir(parents=True)
    (skill / "references").mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: Test overlay.\n---\n\n# Test\n",
        encoding="utf-8",
    )
    (skill / "agents" / "openai.yaml").write_text(
        "interface:\n  display_name: Test\n  short_description: Test overlay\n",
        encoding="utf-8",
    )
    (skill / "references" / "evidence-contract.json").write_text(
        json.dumps(
            {
                "schema": "starframe.plugin_overlay_evidence_contract.v1",
                "source_exposed_names": [exposed_name],
                "endpoint_proof": {"required": True, "accepted_routes": ["local"]},
                "bounded_task_types": ["review"],
                "windows_visible_artifact_required": True,
                "expert_verification_required": True,
                "operator_intent_acceptance_required": True,
                "no_model_text_only_acceptance": True,
                "managed_cache_immutable": True,
                "newest_operator_input_wins": True,
                "forbidden_actions": ["public_action"],
            }
        ),
        encoding="utf-8",
    )


def _fixture(tmp_path: Path) -> tuple[Path, Path, Path, Path, str]:
    skills = tmp_path / "skills"
    cache = tmp_path / "cache"
    source = cache / "market" / "demo" / "1.0.0" / "skills" / "inspect" / "SKILL.md"
    source.parent.mkdir(parents=True)
    source.write_text("---\nname: inspect\ndescription: Inspect.\n---\n", encoding="utf-8")
    import hashlib

    source_sha = hashlib.sha256(source.read_bytes()).hexdigest()
    _write_skill(skills, "starframe-demo-overlay", "demo:inspect")
    (skills / ".whitelist.local").write_text("starframe-demo-overlay\n", encoding="utf-8")
    (skills / ".immutable.local").write_text("starframe-demo-overlay\n", encoding="utf-8")
    config = tmp_path / "config.toml"
    config.write_text('[plugins."demo@market"]\nenabled = true\n', encoding="utf-8")
    registry = tmp_path / "registry.json"
    registry.write_text(
        json.dumps(
            {
                "schema": "starframe.managed_plugin_overlay_registry.v1",
                "overlays": [
                    {
                        "source": {
                            "exposed_name": "demo:inspect",
                            "plugin": "demo",
                            "marketplace": "market",
                            "version": "1.0.0",
                            "relative_path": "market/demo/1.0.0/skills/inspect/SKILL.md",
                            "sha256": source_sha,
                        },
                        "overlay_skill": "starframe-demo-overlay",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    return registry, skills, cache, config, source_sha


def test_overlay_registry_passes_with_hash_bound_admitted_skill(tmp_path: Path) -> None:
    registry, skills, cache, config, _ = _fixture(tmp_path)
    payload = validate_overlay_registry(
        registry_path=registry,
        skills_root=skills,
        plugin_cache=cache,
        config_path=config,
        required_exposed_names=["demo:inspect"],
    )
    assert payload["passed"] is True
    assert payload["summary"] == {
        "overlay_mappings": 1,
        "admitted_mappings": 1,
        "failed_mappings": 0,
        "missing_required": 0,
    }


def test_overlay_registry_fails_closed_on_source_hash_drift(tmp_path: Path) -> None:
    registry, skills, cache, config, _ = _fixture(tmp_path)
    source = cache / "market" / "demo" / "1.0.0" / "skills" / "inspect" / "SKILL.md"
    source.write_text(source.read_text(encoding="utf-8") + "changed\n", encoding="utf-8")
    payload = validate_overlay_registry(
        registry_path=registry,
        skills_root=skills,
        plugin_cache=cache,
        config_path=config,
    )
    assert payload["passed"] is False
    assert "managed_source_hash_drift" in payload["rows"][0]["errors"]


def test_candidate_preflight_can_skip_pin_but_not_contract(tmp_path: Path) -> None:
    registry, skills, cache, config, _ = _fixture(tmp_path)
    (skills / ".whitelist.local").unlink()
    (skills / ".immutable.local").unlink()
    payload = validate_overlay_registry(
        registry_path=registry,
        skills_root=skills,
        plugin_cache=cache,
        config_path=config,
        require_admitted_state=False,
    )
    assert payload["passed"] is True
    contract = skills / "starframe-demo-overlay" / "references" / "evidence-contract.json"
    data = json.loads(contract.read_text(encoding="utf-8"))
    data["operator_intent_acceptance_required"] = False
    contract.write_text(json.dumps(data), encoding="utf-8")
    failed = validate_overlay_registry(
        registry_path=registry,
        skills_root=skills,
        plugin_cache=cache,
        config_path=config,
        require_admitted_state=False,
    )
    assert failed["passed"] is False
    assert "contract_true_field_missing:operator_intent_acceptance_required" in failed["rows"][0]["errors"]
