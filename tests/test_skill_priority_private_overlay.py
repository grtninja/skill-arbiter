from __future__ import annotations

import json

import pytest

import skill_arbiter.skill_priority as priority


def test_private_overlay_appends_without_replacing_canonical_chain(tmp_path, monkeypatch) -> None:
    contract = tmp_path / "contract.json"
    overlay = tmp_path / "overlay.json"
    contract.write_text(
        json.dumps({
            "version": 1,
            "priority_skills": [],
            "chain_templates": [{
                "chain_id": "base-chain",
                "skills": ["skill-hub"],
            }],
            "continuity_basis": [],
            "active_participants": [],
            "bonus_rules": {},
        }),
        encoding="utf-8",
    )
    overlay.write_text(
        json.dumps({
            "chain_templates": [{
                "chain_id": "private-chain",
                "skills": ["skill-hub", "white-hat"],
            }]
        }),
        encoding="utf-8",
    )
    monkeypatch.setattr(priority, "CONTRACT_PATH", contract)
    monkeypatch.setattr(priority, "PRIVATE_CHAIN_OVERLAY_PATH", overlay)
    priority.load_priority_contract.cache_clear()
    try:
        payload = priority.load_priority_contract()
        ids = [row["chain_id"] for row in payload["chain_templates"]]
        assert ids == ["base-chain", "private-chain"]
    finally:
        priority.load_priority_contract.cache_clear()


def test_private_overlay_cannot_override_canonical_chain(tmp_path) -> None:
    payload = {
        "chain_templates": [{"chain_id": "base-chain", "skills": ["skill-hub"]}]
    }
    overlay = {
        "chain_templates": [{"chain_id": "base-chain", "skills": ["white-hat"]}]
    }
    with pytest.raises(ValueError, match="may not replace canonical chain"):
        priority._merge_private_chain_overlay(payload, overlay)


def test_private_identity_metadata_survives_template_normalization() -> None:
    payload = {
        "chain_templates": [{
            "chain_id": "private-chain",
            "skills": ["skill-hub", "white-hat"],
            "private_identity": {
                "capability": "Daybreak",
                "implementation": "Leadrin",
                "config_auto_restore_allowed": False,
            },
        }]
    }

    row = priority.priority_chain_templates(payload)[0]

    assert row["private_identity"] == {
        "capability": "Daybreak",
        "implementation": "Leadrin",
        "config_auto_restore_allowed": False,
    }
