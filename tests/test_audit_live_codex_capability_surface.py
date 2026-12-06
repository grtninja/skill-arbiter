from __future__ import annotations

import json
from pathlib import Path

from scripts.audit_live_codex_capability_surface import audit


def _write_skill(path: Path, name: str, body: str = "") -> Path:
    path.mkdir(parents=True, exist_ok=True)
    skill = path / "SKILL.md"
    skill.write_text(
        "\n".join(
            [
                "---",
                f"name: {name}",
                f"description: Test skill for {name}.",
                "---",
                "",
                f"# {name}",
                body,
                "",
            ]
        ),
        encoding="utf-8",
    )
    return skill


def _write_tier_policy(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "tiers": {"sol_arbiter": {"model": "gpt-5.6-sol", "config_reasoning": "ultra"}},
                "legacy_models_forbidden_for_new_dispatch": ["gpt-5.5", "gpt-5.4", "gpt-5.2"],
            }
        ),
        encoding="utf-8",
    )


def _write_config(path: Path, *, configured_skill: Path, mcp_command: Path) -> None:
    path.write_text(
        "\n".join(
            [
                'model = "gpt-5.6-sol"',
                'review_model = "gpt-5.6-sol"',
                'model_reasoning_effort = "ultra"',
                'plan_mode_reasoning_effort = "ultra"',
                'approval_policy = "never"',
                'sandbox_mode = "danger-full-access"',
                "",
                "[[skills.config]]",
                f'path = "{str(configured_skill).replace(chr(92), chr(92) * 2)}"',
                "enabled = true",
                "",
                '[plugins."demo@market"]',
                "enabled = true",
                "",
                "[mcp_servers.demo]",
                f'command = "{str(mcp_command).replace(chr(92), chr(92) * 2)}"',
                f'cwd = "{str(path.parent).replace(chr(92), chr(92) * 2)}"',
                "required = false",
                "",
                "[apps._default]",
                "enabled = true",
                'default_tools_approval_mode = "approve"',
                "",
            ]
        ),
        encoding="utf-8",
    )


def _write_plugin(cache: Path) -> Path:
    root = cache / "market" / "demo" / "1.2.3"
    manifest = root / ".codex-plugin" / "plugin.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(
        json.dumps(
            {
                "name": "demo",
                "version": "1.2.3",
                "skills": "./skills/",
                "interface": {"capabilities": ["Read", "Write"]},
            }
        ),
        encoding="utf-8",
    )
    return _write_skill(root / "skills" / "inspect", "inspect")


def _audit_fixture(tmp_path: Path):
    codex_home = tmp_path / ".codex"
    skills_root = codex_home / "skills"
    configured = _write_skill(skills_root / "skill-hub", "skill-hub")
    _write_skill(skills_root / "nested-a", "duplicate-name")
    _write_skill(skills_root / "nested-b", "duplicate-name", "Use gpt-5.5 for current work.")
    _write_plugin(codex_home / "plugins" / "cache")
    command = tmp_path / "mcp.exe"
    command.write_bytes(b"test")
    config = codex_home / "config.toml"
    _write_config(config, configured_skill=configured.parent, mcp_command=command)
    tier_policy = tmp_path / "tier.json"
    _write_tier_policy(tier_policy)
    profile = tmp_path / "profile.toml"
    profile.write_text('model = "gpt-5.6-sol"\nmodel_reasoning_effort = "ultra"\n', encoding="utf-8")
    payload = audit(
        codex_home=codex_home,
        config_path=config,
        plugin_cache=codex_home / "plugins" / "cache",
        tier_policy_path=tier_policy,
        profiles=[("test", profile)],
        policy_surfaces=[],
        required_skills=["skill-hub"],
        observed_skills=["skill-hub", "demo:inspect"],
        observed_skill_source="unit_test",
        app_version="26.test",
    )
    return payload


def test_audit_inventories_nested_and_plugin_skills(tmp_path: Path) -> None:
    payload = _audit_fixture(tmp_path)

    assert payload["summary"]["local_skill_entrypoints"] == 3
    assert payload["summary"]["active_plugin_skill_entrypoints"] == 1
    assert payload["required_skill_discovery"] == [
        {
            "name": "skill-hub",
            "filesystem_discoverable": True,
            "observed_in_live_turn_metadata": True,
        }
    ]
    plugin_skill = next(row for row in payload["plugin_skills"] if row["name"] == "inspect")
    assert plugin_skill["exposed_name"] == "demo:inspect"
    assert payload["managed_plugin_overlays"]["configured"] is False


def test_audit_classifies_duplicates_legacy_models_and_approval_drift(tmp_path: Path) -> None:
    payload = _audit_fixture(tmp_path)
    finding_codes = {row["code"] for row in payload["findings"]}

    assert "duplicate_local_skill_name" in finding_codes
    assert "legacy_model_assumption" in finding_codes
    assert "app_approval_mode_conflicts_with_never" in finding_codes
    duplicate = next(row for row in payload["local_duplicate_names"] if row["name"] == "duplicate-name")
    assert duplicate["classification"] == "divergent_duplicate"


def test_policy_surface_xhigh_is_high_but_protective_legacy_reference_is_not(tmp_path: Path) -> None:
    codex_home = tmp_path / ".codex"
    configured = _write_skill(
        codex_home / "skills" / "skill-hub",
        "skill-hub",
        "Never silently dispatch legacy models.\ngpt-5.5 is historical only.",
    )
    command = tmp_path / "mcp.exe"
    command.write_bytes(b"test")
    config = codex_home / "config.toml"
    _write_config(config, configured_skill=configured.parent, mcp_command=command)
    tier_policy = tmp_path / "tier.json"
    _write_tier_policy(tier_policy)
    policy = tmp_path / "AGENTS.md"
    policy.write_text("Preserve gpt-5.5 / xhigh for the owner lane.\n", encoding="utf-8")

    payload = audit(
        codex_home=codex_home,
        config_path=config,
        plugin_cache=codex_home / "plugins" / "cache",
        tier_policy_path=tier_policy,
        profiles=[],
        policy_surfaces=[policy],
        required_skills=["skill-hub"],
        observed_skills=[],
        observed_skill_source="",
        app_version="26.test",
    )

    policy_rows = [row for row in payload["legacy_model_references"] if row["path"] == str(policy)]
    assert {row["model"] for row in policy_rows} == {"gpt-5.5", "xhigh"}
    assert all(row["severity"] == "high" for row in policy_rows)
    protective = next(row for row in payload["legacy_model_references"] if row["path"] == str(configured))
    assert protective["severity"] == "info"


def test_legacy_classification_is_line_local_and_recognizes_extracted_upstream_history(
    tmp_path: Path,
) -> None:
    codex_home = tmp_path / ".codex"
    configured = _write_skill(codex_home / "skills" / "skill-hub", "skill-hub")
    command = tmp_path / "mcp.exe"
    command.write_bytes(b"test")
    config = codex_home / "config.toml"
    _write_config(config, configured_skill=configured.parent, mcp_command=command)
    tier_policy = tmp_path / "tier.json"
    _write_tier_policy(tier_policy)
    policy = tmp_path / "AGENTS.md"
    policy.write_text(
        "WSL exists only as a GPT-5.5 full-agent-mode requirement.\n"
        "Do not run Windows apps from WSL.\n"
        "This file remains larger than the extracted upstream gpt-5.5 base instructions.\n"
        "Do not silently dispatch legacy\n"
        "GPT-5.5/5.4 model IDs.\n",
        encoding="utf-8",
    )

    payload = audit(
        codex_home=codex_home,
        config_path=config,
        plugin_cache=codex_home / "plugins" / "cache",
        tier_policy_path=tier_policy,
        profiles=[],
        policy_surfaces=[policy],
        required_skills=["skill-hub"],
        observed_skills=[],
        observed_skill_source="",
        app_version="26.test",
    )

    rows = [row for row in payload["legacy_model_references"] if row["path"] == str(policy)]
    assert [(row["line"], row["model"], row["severity"]) for row in rows] == [
        (1, "gpt-5.5", "high"),
        (3, "gpt-5.5", "info"),
        (5, "gpt-5.5", "info"),
    ]
