from __future__ import annotations

import json
from pathlib import Path

import yaml

from skill_arbiter.frontmatter_migration import (
    apply_migration_candidates,
    build_migration_candidates,
    migrate_frontmatter_text,
)


LEGACY = """---
name: demo
author: grtninja
canonical_source: https://example.invalid/demo
description: >-
  A multiline description that must remain readable.
---

# Demo
"""


def test_migration_moves_attribution_without_reformatting_body() -> None:
    result = migrate_frontmatter_text(LEGACY)
    assert result["changed"] is True
    assert result["errors"] == []
    assert "author: grtninja\ncanonical_source:" not in result["text"]
    assert "metadata:\n  author: grtninja\n  canonical_source:" in result["text"]
    assert result["text"].endswith("# Demo\n")
    frontmatter = yaml.safe_load(result["text"].split("---", 2)[1])
    assert frontmatter["metadata"]["author"] == "grtninja"


def test_migration_is_idempotent() -> None:
    first = migrate_frontmatter_text(LEGACY)
    second = migrate_frontmatter_text(first["text"])
    assert second["changed"] is False
    assert second["errors"] == []


def test_migration_normalizes_description_placeholders_only() -> None:
    text = """---
name: demo
description: Use <PRIVATE_REPO_A> through <repo-root> safely.
---

Keep <PRIVATE_REPO_A> in the body.
"""
    result = migrate_frontmatter_text(text)
    assert result["changed"] is True
    assert result["normalized_description_placeholders"] == ["PRIVATE_REPO_A", "repo-root"]
    assert "description: Use $PRIVATE_REPO_A through $repo-root safely." in result["text"]
    assert "Keep <PRIVATE_REPO_A> in the body." in result["text"]


def test_migration_blocks_unknown_top_level_key() -> None:
    result = migrate_frontmatter_text(LEGACY.replace("author: grtninja", "author: grtninja\nhooks: unsafe"))
    assert result["changed"] is False
    assert result["errors"] == ["unsupported_top_level_keys:hooks"]


def test_candidate_build_and_apply_preserve_verified_backup(tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    source = source_root / "demo" / "SKILL.md"
    source.parent.mkdir(parents=True)
    source.write_text(LEGACY, encoding="utf-8")
    candidate_root = tmp_path / "candidate"
    report = build_migration_candidates(candidate_root=source_root, output_root=candidate_root)
    assert report["summary"] == {"skills_scanned": 1, "candidates_written": 1, "blocked": 0}
    backup_root = tmp_path / "backup"
    applied = apply_migration_candidates(
        candidate_root=candidate_root,
        source_root=source_root,
        backup_root=backup_root,
        report=json.loads(json.dumps(report)),
    )
    assert applied["applied_count"] == 1
    assert (backup_root / "demo" / "SKILL.md").read_text(encoding="utf-8") == LEGACY
    assert "metadata:" in source.read_text(encoding="utf-8")


def test_blocked_changed_candidate_is_not_written_or_hashed(tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    source = source_root / "blocked" / "SKILL.md"
    source.parent.mkdir(parents=True)
    source.write_text(
        LEGACY.replace("description: >-", 'description: "compare a < b"').replace(
            "  A multiline description that must remain readable.\n", ""
        ),
        encoding="utf-8",
    )
    candidate_root = tmp_path / "candidate"
    report = build_migration_candidates(candidate_root=source_root, output_root=candidate_root)
    row = report["rows"][0]
    assert row["changed"] is True
    assert row["written"] is False
    assert row["candidate_path"] == ""
    assert row["candidate_sha256"] == ""
    assert report["summary"]["candidates_written"] == 0
    assert report["summary"]["blocked"] == 1
    assert not (candidate_root / "blocked" / "SKILL.md").exists()
