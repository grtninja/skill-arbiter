from __future__ import annotations

import hashlib
import json
from pathlib import Path

from skill_arbiter.skill_metadata_compat import (
    PROFILE_SCHEMA,
    validate_skill_metadata,
)


def _profiles(tmp_path: Path) -> Path:
    path = tmp_path / "profiles.json"
    path.write_text(
        json.dumps(
            {
                "schema": PROFILE_SCHEMA,
                "profiles": {
                    "gstack-v1": {
                        "required_keys": ["name", "description"],
                        "allowed_keys": [
                            "name",
                            "description",
                            "allowed-tools",
                            "preamble-tier",
                            "version",
                            "triggers",
                            "hooks",
                        ],
                        "types": {
                            "name": "string",
                            "description": "string",
                            "allowed-tools": "list[string]",
                            "preamble-tier": "integer",
                            "version": "string",
                            "triggers": "list[string]",
                            "hooks": "object",
                        },
                        "runtime_sensitive_keys": ["hooks"],
                        "integer_ranges": {"preamble-tier": {"minimum": 1, "maximum": 4}},
                        "folder_name_aliases": {"demo": "demo-alias"},
                        "require_semver": True,
                        "enforce_folder_name": True,
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    return path


def _skill(tmp_path: Path, frontmatter: str, body: str = "# Demo\n") -> Path:
    root = tmp_path / "demo"
    root.mkdir()
    (root / "SKILL.md").write_text(f"---\n{frontmatter}\n---\n{body}", encoding="utf-8")
    return root


def test_gstack_profile_accepts_additive_metadata_without_stripping(tmp_path: Path) -> None:
    root = _skill(
        tmp_path,
        "\n".join(
            [
                "name: demo-alias",
                "preamble-tier: 3",
                "version: 1.0.0",
                "description: UTF-8 skill — preserved",
                "triggers:",
                "  - second opinion",
                "allowed-tools:",
                "  - Read",
            ]
        ),
    )
    row = validate_skill_metadata(root, profile_name="gstack-v1", profiles_path=_profiles(tmp_path))
    assert row["passed"] is True
    assert row["runtime_sensitive_keys_present"] == []
    assert row["execution_admission_state"] == "schema_only_no_execution_widening"


def test_profile_rejects_unknown_metadata_key(tmp_path: Path) -> None:
    root = _skill(tmp_path, "name: demo-alias\ndescription: Demo\nunreviewed-authority: true")
    row = validate_skill_metadata(root, profile_name="gstack-v1", profiles_path=_profiles(tmp_path))
    assert row["passed"] is False
    assert any("unexpected keys" in error for error in row["errors"])


def test_runtime_sensitive_metadata_needs_separate_admission(tmp_path: Path) -> None:
    root = _skill(
        tmp_path,
        "\n".join(
            [
                "name: demo-alias",
                "description: Demo",
                "hooks:",
                "  PreToolUse:",
                "    - matcher: Bash",
            ]
        ),
    )
    row = validate_skill_metadata(root, profile_name="gstack-v1", profiles_path=_profiles(tmp_path))
    assert row["passed"] is True
    assert row["runtime_sensitive_keys_present"] == ["hooks"]
    assert row["execution_admission_state"] == "separate_review_required"

    strict = validate_skill_metadata(
        root,
        profile_name="gstack-v1",
        profiles_path=_profiles(tmp_path),
        require_no_runtime_sensitive=True,
    )
    assert strict["passed"] is False


def test_expected_hash_pin_fails_closed(tmp_path: Path) -> None:
    root = _skill(tmp_path, "name: demo-alias\ndescription: Demo")
    row = validate_skill_metadata(
        root,
        profile_name="gstack-v1",
        profiles_path=_profiles(tmp_path),
        expected_sha256="0" * 64,
    )
    assert row["passed"] is False
    assert row["source_hash_matches"] is False

    actual = hashlib.sha256((root / "SKILL.md").read_bytes()).hexdigest()
    pinned = validate_skill_metadata(
        root,
        profile_name="gstack-v1",
        profiles_path=_profiles(tmp_path),
        expected_sha256=actual,
    )
    assert pinned["passed"] is True


def test_folder_name_mismatch_is_not_silently_normalized(tmp_path: Path) -> None:
    root = _skill(tmp_path, "name: another-name\ndescription: Demo")
    row = validate_skill_metadata(root, profile_name="gstack-v1", profiles_path=_profiles(tmp_path))
    assert row["passed"] is False
    assert any("does not match folder" in error for error in row["errors"])


def test_explicit_folder_alias_is_accepted_without_global_relaxation(tmp_path: Path) -> None:
    root = _skill(tmp_path, "name: demo-alias\ndescription: Demo")
    row = validate_skill_metadata(root, profile_name="gstack-v1", profiles_path=_profiles(tmp_path))
    assert row["passed"] is True
