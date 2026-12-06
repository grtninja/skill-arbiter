from __future__ import annotations

from pathlib import Path

from scripts.validate_main_expert_reasoning_policy import REQUIRED_SURFACES, validate


def test_main_expert_reasoning_policy_surfaces_pass() -> None:
    payload = validate(Path(__file__).resolve().parents[1])
    assert payload["ok"], payload
    assert payload["high_count"] == 0
    assert "references/main-expert-no-self-nerf-policy-20260612.md" in payload["checked_surfaces"]


def test_main_expert_policy_validator_uses_affirmative_contract() -> None:
    assert "Apply high effort and thorough reasoning" in REQUIRED_SURFACES["AGENTS.md"]
    assert "Continue productive work" in REQUIRED_SURFACES["AGENTS.md"]
    assert "Main expert threads preserve" in REQUIRED_SURFACES["SKILL.md"]
    assert "Main expert threads must not lower reasoning" not in REQUIRED_SURFACES["AGENTS.md"]
