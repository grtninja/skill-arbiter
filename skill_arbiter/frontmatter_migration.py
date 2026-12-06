"""Candidate-first migration of legacy skill attribution into metadata."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
from typing import Any

import yaml


ALLOWED_FRONTMATTER_KEYS = frozenset({"name", "description", "license", "allowed-tools", "metadata"})
MIGRATABLE_ATTRIBUTION_KEYS = ("author", "canonical_source")
TOP_LEVEL_ATTRIBUTION_RE = re.compile(r"^(author|canonical_source):\s*(.*)$")
DESCRIPTION_PLACEHOLDER_RE = re.compile(r"<([A-Za-z0-9_-]+)>")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def migrate_frontmatter_text(text: str) -> dict[str, Any]:
    """Return a minimally edited candidate with legacy attribution nested."""

    lines = text.splitlines(keepends=True)
    errors: list[str] = []
    if not lines or lines[0].strip() != "---":
        return {"changed": False, "text": text, "moved_keys": [], "errors": ["missing_frontmatter_start"]}
    end_index = next((index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---"), None)
    if end_index is None:
        return {"changed": False, "text": text, "moved_keys": [], "errors": ["missing_frontmatter_end"]}
    frontmatter_text = "".join(lines[1:end_index])
    try:
        data = yaml.safe_load(frontmatter_text) or {}
    except yaml.YAMLError:
        return {"changed": False, "text": text, "moved_keys": [], "errors": ["frontmatter_yaml_invalid"]}
    if not isinstance(data, dict):
        return {"changed": False, "text": text, "moved_keys": [], "errors": ["frontmatter_not_object"]}
    unexpected = sorted(set(data) - ALLOWED_FRONTMATTER_KEYS - set(MIGRATABLE_ATTRIBUTION_KEYS))
    if unexpected:
        errors.append(f"unsupported_top_level_keys:{','.join(unexpected)}")
    moved = [key for key in MIGRATABLE_ATTRIBUTION_KEYS if key in data]
    if errors:
        return {"changed": False, "text": text, "moved_keys": moved, "errors": errors}
    candidate = text
    if moved:
        metadata = data.get("metadata")
        if metadata is None:
            metadata = {}
        if not isinstance(metadata, dict):
            return {"changed": False, "text": text, "moved_keys": moved, "errors": ["metadata_not_object"]}
        for key in moved:
            if key in metadata and metadata[key] != data[key]:
                errors.append(f"metadata_conflict:{key}")
        if errors:
            return {"changed": False, "text": text, "moved_keys": moved, "errors": errors}

        raw_values: dict[str, str] = {}
        remove_indexes: list[int] = []
        for index in range(1, end_index):
            line = lines[index].rstrip("\r\n")
            match = TOP_LEVEL_ATTRIBUTION_RE.match(line)
            if match and match.group(1) in moved:
                raw_values[match.group(1)] = match.group(2)
                remove_indexes.append(index)
        if set(raw_values) != set(moved):
            return {
                "changed": False,
                "text": text,
                "moved_keys": moved,
                "errors": ["attribution_source_line_not_simple_scalar"],
            }

        newline = "\r\n" if "\r\n" in text else "\n"
        insertion_index = min(remove_indexes)
        remaining = [line for index, line in enumerate(lines) if index not in set(remove_indexes)]
        metadata_index = next(
            (index for index, line in enumerate(remaining) if line.rstrip("\r\n") == "metadata:"),
            None,
        )
        additions = [f"  {key}: {raw_values[key]}{newline}" for key in moved if key not in metadata]
        if metadata_index is None:
            block = [f"metadata:{newline}", *additions]
            remaining[insertion_index:insertion_index] = block
        else:
            remaining[metadata_index + 1 : metadata_index + 1] = additions
        candidate = "".join(remaining)

    candidate_lines_with_endings = candidate.splitlines(keepends=True)
    candidate_end_with_endings = next(
        index
        for index, line in enumerate(candidate_lines_with_endings[1:], start=1)
        if line.strip() == "---"
    )
    description_active = False
    normalized_placeholders: list[str] = []
    for index in range(1, candidate_end_with_endings):
        raw_line = candidate_lines_with_endings[index]
        content = raw_line.rstrip("\r\n")
        if content.startswith("description:"):
            description_active = True
        elif description_active and content and not content[0].isspace() and ":" in content:
            description_active = False
        if description_active:
            matches = DESCRIPTION_PLACEHOLDER_RE.findall(content)
            if matches:
                normalized_placeholders.extend(matches)
                candidate_lines_with_endings[index] = DESCRIPTION_PLACEHOLDER_RE.sub(
                    lambda match: f"${match.group(1)}", raw_line
                )
    candidate = "".join(candidate_lines_with_endings)
    try:
        candidate_lines = candidate.splitlines()
        candidate_end = next(index for index, line in enumerate(candidate_lines[1:], start=1) if line.strip() == "---")
        candidate_data = yaml.safe_load("\n".join(candidate_lines[1:candidate_end])) or {}
    except (yaml.YAMLError, StopIteration):
        return {"changed": False, "text": text, "moved_keys": moved, "errors": ["candidate_yaml_invalid"]}
    for key in moved:
        if key in candidate_data or candidate_data.get("metadata", {}).get(key) != data[key]:
            errors.append(f"candidate_attribution_mismatch:{key}")
    if "<" in str(candidate_data.get("description", "")) or ">" in str(candidate_data.get("description", "")):
        errors.append("candidate_description_angle_bracket_remaining")
    return {
        "changed": candidate != text,
        "text": candidate,
        "moved_keys": moved,
        "normalized_description_placeholders": sorted(set(normalized_placeholders)),
        "errors": errors,
    }


def build_migration_candidates(*, candidate_root: Path, output_root: Path) -> dict[str, Any]:
    """Write candidate SKILL.md files without mutating the source tree."""

    candidate_root = candidate_root.resolve()
    output_root = output_root.resolve()
    rows: list[dict[str, Any]] = []
    for path in sorted(candidate_root.glob("*/SKILL.md")):
        source = path.read_text(encoding="utf-8")
        result = migrate_frontmatter_text(source)
        output = output_root / path.parent.name / "SKILL.md"
        written = bool(result["changed"] and not result["errors"])
        if written:
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(result["text"], encoding="utf-8", newline="")
        rows.append(
            {
                "skill": path.parent.name,
                "source_path": str(path),
                "source_sha256": _sha256_bytes(path.read_bytes()),
                "candidate_path": str(output) if written else "",
                "candidate_sha256": _sha256_bytes(output.read_bytes()) if written else "",
                "changed": result["changed"],
                "written": written,
                "moved_keys": result["moved_keys"],
                "normalized_description_placeholders": result.get("normalized_description_placeholders", []),
                "errors": result["errors"],
            }
        )
    return {
        "schema": "starframe.skill_frontmatter_metadata_migration.v1",
        "generated_at": _now(),
        "candidate_root": str(candidate_root),
        "output_root": str(output_root),
        "summary": {
            "skills_scanned": len(rows),
            "candidates_written": sum(1 for row in rows if row["written"]),
            "blocked": sum(1 for row in rows if row["errors"]),
        },
        "rows": rows,
    }


def apply_migration_candidates(
    *, candidate_root: Path, source_root: Path, backup_root: Path, report: dict[str, Any]
) -> dict[str, Any]:
    """Apply a previously built candidate set after source-hash verification."""

    candidate_root = candidate_root.resolve()
    source_root = source_root.resolve()
    backup_root = backup_root.resolve()
    applied: list[dict[str, Any]] = []
    for row in report.get("rows", []):
        if not row.get("changed") or row.get("errors"):
            continue
        skill = str(row["skill"])
        source = (source_root / skill / "SKILL.md").resolve()
        candidate = (candidate_root / skill / "SKILL.md").resolve()
        backup = (backup_root / skill / "SKILL.md").resolve()
        if source.parent.parent != source_root or candidate.parent.parent != candidate_root or backup.parent.parent != backup_root:
            raise ValueError(f"unsafe migration path for {skill}")
        if _sha256_bytes(source.read_bytes()) != row["source_sha256"]:
            raise ValueError(f"source drift before migration apply: {skill}")
        if _sha256_bytes(candidate.read_bytes()) != row["candidate_sha256"]:
            raise ValueError(f"candidate drift before migration apply: {skill}")
        backup.parent.mkdir(parents=True, exist_ok=True)
        backup.write_bytes(source.read_bytes())
        source.write_bytes(candidate.read_bytes())
        applied.append(
            {
                "skill": skill,
                "source_path": str(source),
                "backup_path": str(backup),
                "before_sha256": row["source_sha256"],
                "after_sha256": row["candidate_sha256"],
            }
        )
    return {
        "schema": "starframe.skill_frontmatter_metadata_migration_apply.v1",
        "generated_at": _now(),
        "applied_count": len(applied),
        "rows": applied,
    }
