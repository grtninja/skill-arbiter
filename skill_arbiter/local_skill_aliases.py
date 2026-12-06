from __future__ import annotations

import hashlib
import json
import os
import re
from collections import defaultdict
from pathlib import Path, PurePosixPath
from typing import Any, Iterable, Mapping

from .skill_metadata_compat import MetadataCompatibilityError, parse_frontmatter


REGISTRY_SCHEMA = "starframe.local_skill_alias_registry.v1"
REPORT_SCHEMA = "starframe.local_skill_alias_validation.v1"
SKIP_PARTS = {".git", ".stale", "__pycache__", "node_modules"}
_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class LocalSkillAliasError(ValueError):
    """Raised when an alias registry cannot be interpreted safely."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _relative_path(value: str) -> Path:
    candidate = PurePosixPath(value.replace("\\", "/"))
    if candidate.is_absolute() or not candidate.parts or ".." in candidate.parts:
        raise LocalSkillAliasError(f"registry path must stay relative to the skills root: {value!r}")
    return Path(*candidate.parts)


def _resolve(skills_root: Path, value: str) -> Path:
    root = skills_root.resolve()
    resolved = (root / _relative_path(value)).resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise LocalSkillAliasError(f"registry path escapes the skills root: {value!r}") from exc
    return resolved


def _load_registry(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(payload, dict):
        raise LocalSkillAliasError("alias registry must be a JSON object")
    if payload.get("schema") != REGISTRY_SCHEMA:
        raise LocalSkillAliasError(
            f"unsupported registry schema {payload.get('schema')!r}; expected {REGISTRY_SCHEMA!r}"
        )
    aliases = payload.get("namespaced_local_overlays")
    identical = payload.get("accepted_identical_duplicates")
    if not isinstance(aliases, list) or not isinstance(identical, list):
        raise LocalSkillAliasError(
            "registry requires namespaced_local_overlays and accepted_identical_duplicates lists"
        )
    return payload


def _source_for(logical_path: Path, overrides: Mapping[Path, Path]) -> Path:
    return overrides.get(logical_path.resolve(), logical_path)


def _skill_name(path: Path) -> str:
    metadata, _ = parse_frontmatter(path)
    name = metadata.get("name")
    if not isinstance(name, str) or not _NAME_RE.fullmatch(name) or len(name) > 64:
        raise LocalSkillAliasError(f"invalid skill name in {path}: {name!r}")
    return name


def _agent_display_name(path: Path) -> str | None:
    text = path.read_text(encoding="utf-8-sig", errors="strict")
    try:
        import yaml  # type: ignore[import-not-found]
    except ModuleNotFoundError:
        match = re.search(r"^\s*display_name\s*:\s*[\"']?(.*?)[\"']?\s*$", text, re.MULTILINE)
        return match.group(1) if match else None
    try:
        payload = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise LocalSkillAliasError(f"invalid agents/openai.yaml: {path}: {exc}") from exc
    if not isinstance(payload, dict):
        return None
    interface = payload.get("interface")
    if not isinstance(interface, dict):
        return None
    value = interface.get("display_name")
    return value if isinstance(value, str) else None


def _iter_skill_files(skills_root: Path) -> Iterable[Path]:
    if not skills_root.is_dir():
        return []
    return (
        path
        for path in sorted(skills_root.rglob("SKILL.md"), key=lambda item: str(item).lower())
        if not any(part in SKIP_PARTS for part in path.relative_to(skills_root).parts)
    )


def _check_hash(
    *,
    logical_path: Path,
    source_path: Path,
    expected: str,
    findings: list[dict[str, Any]],
    finding_id: str,
) -> str | None:
    if not source_path.is_file():
        findings.append(
            {
                "severity": "high",
                "code": "registered_file_missing",
                "id": finding_id,
                "path": str(logical_path),
                "source_path": str(source_path),
            }
        )
        return None
    observed = sha256_file(source_path)
    if observed.lower() != expected.lower():
        findings.append(
            {
                "severity": "high",
                "code": "registered_file_hash_drift",
                "id": finding_id,
                "path": str(logical_path),
                "source_path": str(source_path),
                "expected_sha256": expected,
                "observed_sha256": observed,
            }
        )
    return observed


def _validate_complete_local_tree(
    *,
    root: Path,
    entry: Mapping[str, Any],
    overrides: Mapping[Path, Path],
    findings: list[dict[str, Any]],
) -> list[dict[str, str]]:
    entry_id = str(entry.get("id") or "")
    folder = _resolve(root, str(entry.get("local_folder") or entry.get("local_alias") or ""))
    raw_manifest = entry.get("local_tree_manifest")
    if entry.get("preserve_complete_local_tree") is not True or not isinstance(raw_manifest, list):
        findings.append({"severity": "high", "code": "complete_local_tree_manifest_missing", "id": entry_id})
        return []
    expected: dict[str, str] = {}
    for row in raw_manifest:
        if not isinstance(row, dict):
            findings.append({"severity": "high", "code": "local_tree_manifest_invalid", "id": entry_id})
            continue
        relative = PurePosixPath(str(row.get("path") or "").replace("\\", "/"))
        digest = str(row.get("sha256") or "").lower()
        if relative.is_absolute() or not relative.parts or ".." in relative.parts or not re.fullmatch(r"[0-9a-f]{64}", digest):
            findings.append({"severity": "high", "code": "local_tree_manifest_invalid", "id": entry_id})
            continue
        key = relative.as_posix()
        if key in expected:
            findings.append({"severity": "high", "code": "local_tree_manifest_duplicate", "id": entry_id, "path": key})
        expected[key] = digest

    actual: set[str] = set()
    if not folder.is_dir() or folder.is_symlink():
        findings.append({"severity": "high", "code": "local_tree_root_missing_or_symlink", "id": entry_id, "path": str(folder)})
    else:
        for current, directories, files in os.walk(folder, followlinks=False):
            current_path = Path(current)
            for name in list(directories):
                path = current_path / name
                if path.is_symlink():
                    findings.append({"severity": "high", "code": "local_tree_symlink_forbidden", "id": entry_id, "path": str(path)})
                    directories.remove(name)
            for name in files:
                path = current_path / name
                if path.is_symlink():
                    findings.append({"severity": "high", "code": "local_tree_symlink_forbidden", "id": entry_id, "path": str(path)})
                    continue
                if path.is_file():
                    actual.add(path.relative_to(folder).as_posix())
    for logical in overrides:
        try:
            actual.add(logical.relative_to(folder).as_posix())
        except ValueError:
            pass

    for relative in sorted(set(expected) - actual):
        findings.append({"severity": "high", "code": "local_tree_registered_file_missing", "id": entry_id, "path": relative})
    for relative in sorted(actual - set(expected)):
        findings.append({"severity": "high", "code": "local_tree_unregistered_file", "id": entry_id, "path": relative})
    observed_rows: list[dict[str, str]] = []
    for relative in sorted(actual & set(expected)):
        logical = (folder / Path(*PurePosixPath(relative).parts)).resolve()
        source = _source_for(logical, overrides)
        if not source.is_file() or source.is_symlink():
            findings.append({"severity": "high", "code": "local_tree_registered_file_missing", "id": entry_id, "path": relative})
            continue
        observed = sha256_file(source)
        observed_rows.append({"path": relative, "sha256": observed})
        if observed != expected[relative]:
            findings.append({"severity": "high", "code": "local_tree_file_hash_drift", "id": entry_id, "path": relative, "expected_sha256": expected[relative], "observed_sha256": observed})
    return observed_rows


def validate_local_skill_aliases(
    *,
    skills_root: Path,
    registry_path: Path,
    overrides: Mapping[Path, Path] | None = None,
    excluded_paths: Iterable[Path] | None = None,
) -> dict[str, Any]:
    """Validate namespaced local overlays and intentional identical mirrors.

    Overrides map logical live files to candidate files. This makes the same
    validator usable before and after a live edit without copying the whole
    skills tree or weakening the post-apply gate.
    """

    root = skills_root.resolve()
    registry = _load_registry(registry_path)
    normalized_overrides = {
        logical.resolve(): source.resolve() for logical, source in (overrides or {}).items()
    }
    normalized_exclusions = {path.resolve() for path in (excluded_paths or [])}
    findings: list[dict[str, Any]] = []
    skill_rows: list[dict[str, Any]] = []
    names: dict[str, list[Path]] = defaultdict(list)

    logical_skill_files = [
        path.resolve()
        for path in _iter_skill_files(root)
        if path.resolve() not in normalized_exclusions
    ]
    for logical_path in normalized_overrides:
        if logical_path.name == "SKILL.md" and logical_path not in logical_skill_files:
            logical_skill_files.append(logical_path)

    for logical_path in sorted(logical_skill_files, key=lambda item: str(item).lower()):
        source_path = _source_for(logical_path, normalized_overrides)
        try:
            name = _skill_name(source_path)
        except (OSError, UnicodeError, MetadataCompatibilityError, LocalSkillAliasError) as exc:
            findings.append(
                {
                    "severity": "high",
                    "code": "skill_frontmatter_invalid",
                    "path": str(logical_path),
                    "source_path": str(source_path),
                    "detail": str(exc),
                }
            )
            continue
        names[name].append(logical_path.resolve())
        skill_rows.append(
            {
                "name": name,
                "path": str(logical_path.resolve()),
                "source_path": str(source_path),
                "sha256": sha256_file(source_path),
                "overridden": source_path.resolve() != logical_path.resolve(),
            }
        )

    alias_rows: list[dict[str, Any]] = []
    for entry in registry["namespaced_local_overlays"]:
        if not isinstance(entry, dict):
            raise LocalSkillAliasError("namespaced_local_overlays entries must be objects")
        entry_id = str(entry.get("id") or "")
        canonical_name = str(entry.get("canonical_name") or "")
        local_alias = str(entry.get("local_alias") or "")
        if not entry_id or not _NAME_RE.fullmatch(canonical_name) or not _NAME_RE.fullmatch(local_alias):
            raise LocalSkillAliasError(f"invalid namespaced overlay entry: {entry!r}")
        if canonical_name == local_alias:
            raise LocalSkillAliasError(f"local alias must differ from canonical name: {entry_id}")

        system_skill = _resolve(root, str(entry["system_skill_path"]))
        local_skill = _resolve(root, str(entry["local_skill_path"]))
        system_source = _source_for(system_skill, normalized_overrides)
        local_source = _source_for(local_skill, normalized_overrides)
        system_agent = _resolve(root, str(entry["system_agent_path"]))
        local_agent = _resolve(root, str(entry["local_agent_path"]))
        system_agent_source = _source_for(system_agent, normalized_overrides)
        local_agent_source = _source_for(local_agent, normalized_overrides)
        local_tree_manifest = _validate_complete_local_tree(
            root=root,
            entry=entry,
            overrides=normalized_overrides,
            findings=findings,
        )

        _check_hash(
            logical_path=system_skill,
            source_path=system_source,
            expected=str(entry["system_skill_sha256"]),
            findings=findings,
            finding_id=entry_id,
        )
        _check_hash(
            logical_path=local_skill,
            source_path=local_source,
            expected=str(entry["local_skill_sha256"]),
            findings=findings,
            finding_id=entry_id,
        )
        _check_hash(
            logical_path=system_agent,
            source_path=system_agent_source,
            expected=str(entry["system_agent_sha256"]),
            findings=findings,
            finding_id=entry_id,
        )
        _check_hash(
            logical_path=local_agent,
            source_path=local_agent_source,
            expected=str(entry["local_agent_sha256"]),
            findings=findings,
            finding_id=entry_id,
        )

        observed_system_name: str | None = None
        observed_local_name: str | None = None
        if system_source.is_file():
            try:
                observed_system_name = _skill_name(system_source)
            except (OSError, UnicodeError, MetadataCompatibilityError, LocalSkillAliasError):
                pass
        if local_source.is_file():
            try:
                observed_local_name = _skill_name(local_source)
            except (OSError, UnicodeError, MetadataCompatibilityError, LocalSkillAliasError):
                pass
        if observed_system_name != canonical_name:
            findings.append(
                {
                    "severity": "high",
                    "code": "canonical_system_name_mismatch",
                    "id": entry_id,
                    "expected": canonical_name,
                    "observed": observed_system_name,
                    "path": str(system_skill),
                }
            )
        if observed_local_name != local_alias:
            findings.append(
                {
                    "severity": "high",
                    "code": "local_alias_name_mismatch",
                    "id": entry_id,
                    "expected": local_alias,
                    "observed": observed_local_name,
                    "path": str(local_skill),
                }
            )

        expected_folder = str(entry.get("local_folder") or local_alias)
        if local_skill.parent.name != expected_folder:
            findings.append(
                {
                    "severity": "high",
                    "code": "local_folder_preservation_mismatch",
                    "id": entry_id,
                    "expected": expected_folder,
                    "observed": local_skill.parent.name,
                    "path": str(local_skill),
                }
            )

        display_name: str | None = None
        if local_agent_source.is_file():
            try:
                display_name = _agent_display_name(local_agent_source)
            except (OSError, UnicodeError, LocalSkillAliasError) as exc:
                findings.append(
                    {
                        "severity": "high",
                        "code": "local_agent_metadata_invalid",
                        "id": entry_id,
                        "path": str(local_agent),
                        "detail": str(exc),
                    }
                )
        expected_display = str(entry.get("local_display_name") or "")
        if display_name != expected_display:
            findings.append(
                {
                    "severity": "high",
                    "code": "local_alias_display_name_mismatch",
                    "id": entry_id,
                    "expected": expected_display,
                    "observed": display_name,
                    "path": str(local_agent),
                }
            )

        canonical_paths = names.get(canonical_name, [])
        alias_paths = names.get(local_alias, [])
        if canonical_paths != [system_skill.resolve()]:
            findings.append(
                {
                    "severity": "high",
                    "code": "canonical_name_not_unique_to_system_skill",
                    "id": entry_id,
                    "name": canonical_name,
                    "paths": [str(path) for path in canonical_paths],
                }
            )
        if alias_paths != [local_skill.resolve()]:
            findings.append(
                {
                    "severity": "high",
                    "code": "local_alias_not_unique",
                    "id": entry_id,
                    "name": local_alias,
                    "paths": [str(path) for path in alias_paths],
                }
            )

        alias_rows.append(
            {
                "id": entry_id,
                "canonical_name": canonical_name,
                "local_alias": local_alias,
                "system_skill_path": str(system_skill),
                "local_skill_path": str(local_skill),
                "local_display_name": display_name,
                "local_folder": local_skill.parent.name,
                "local_tree_manifest": local_tree_manifest,
            }
        )

    accepted_duplicate_names: set[str] = set()
    identical_rows: list[dict[str, Any]] = []
    for entry in registry["accepted_identical_duplicates"]:
        if not isinstance(entry, dict):
            raise LocalSkillAliasError("accepted_identical_duplicates entries must be objects")
        name = str(entry.get("name") or "")
        path_values = entry.get("skill_paths")
        if not _NAME_RE.fullmatch(name) or not isinstance(path_values, list) or len(path_values) < 2:
            raise LocalSkillAliasError(f"invalid accepted duplicate entry: {entry!r}")
        paths = [_resolve(root, str(value)) for value in path_values]
        expected_hash = str(entry.get("skill_sha256") or "")
        accepted_duplicate_names.add(name)
        observed_hashes: list[str] = []
        for logical_path in paths:
            source_path = _source_for(logical_path, normalized_overrides)
            observed = _check_hash(
                logical_path=logical_path,
                source_path=source_path,
                expected=expected_hash,
                findings=findings,
                finding_id=f"identical:{name}",
            )
            if observed:
                observed_hashes.append(observed)
            try:
                observed_name = _skill_name(source_path)
            except (OSError, UnicodeError, MetadataCompatibilityError, LocalSkillAliasError):
                observed_name = None
            if observed_name != name:
                findings.append(
                    {
                        "severity": "high",
                        "code": "accepted_duplicate_name_mismatch",
                        "name": name,
                        "path": str(logical_path),
                        "observed": observed_name,
                    }
                )
        indexed_paths = names.get(name, [])
        if indexed_paths != [path.resolve() for path in sorted(paths, key=lambda item: str(item).lower())]:
            findings.append(
                {
                    "severity": "high",
                    "code": "accepted_duplicate_path_set_mismatch",
                    "name": name,
                    "expected_paths": [str(path) for path in paths],
                    "observed_paths": [str(path) for path in indexed_paths],
                }
            )
        if len(set(observed_hashes)) > 1:
            findings.append(
                {
                    "severity": "high",
                    "code": "accepted_duplicate_became_divergent",
                    "name": name,
                    "hashes": observed_hashes,
                }
            )
        identical_rows.append(
            {
                "name": name,
                "paths": [str(path) for path in paths],
                "sha256": observed_hashes[0] if observed_hashes else None,
            }
        )

    duplicate_rows: list[dict[str, Any]] = []
    for name, paths in sorted(names.items()):
        if len(paths) < 2:
            continue
        row = {"name": name, "paths": [str(path) for path in paths]}
        duplicate_rows.append(row)
        if name not in accepted_duplicate_names:
            findings.append(
                {
                    "severity": "high",
                    "code": "unregistered_duplicate_skill_name",
                    **row,
                }
            )

    high_count = sum(1 for row in findings if row["severity"] == "high")
    return {
        "schema": REPORT_SCHEMA,
        "skills_root": str(root),
        "registry_path": str(registry_path.resolve()),
        "overrides": [
            {"logical_path": str(logical), "source_path": str(source)}
            for logical, source in sorted(normalized_overrides.items(), key=lambda item: str(item[0]).lower())
        ],
        "excluded_paths": [str(path) for path in sorted(normalized_exclusions, key=str)],
        "summary": {
            "skill_entrypoints": len(skill_rows),
            "unique_names": len(names),
            "duplicate_name_groups": len(duplicate_rows),
            "registered_namespaced_overlays": len(alias_rows),
            "accepted_identical_duplicate_groups": len(identical_rows),
            "finding_count": len(findings),
            "high_count": high_count,
        },
        "namespaced_local_overlays": alias_rows,
        "accepted_identical_duplicates": identical_rows,
        "duplicate_names": duplicate_rows,
        "findings": findings,
        "passed": high_count == 0,
    }


def build_overrides(skills_root: Path, values: Iterable[str]) -> dict[Path, Path]:
    overrides: dict[Path, Path] = {}
    for value in values:
        if "=" not in value:
            raise LocalSkillAliasError(f"override must use RELATIVE_PATH=SOURCE_PATH: {value!r}")
        relative, source = value.split("=", 1)
        logical = _resolve(skills_root, relative)
        candidate = Path(source).expanduser().resolve()
        if not candidate.is_file():
            raise LocalSkillAliasError(f"override source is missing: {candidate}")
        overrides[logical] = candidate
    return overrides


def build_exclusions(skills_root: Path, values: Iterable[str]) -> set[Path]:
    return {_resolve(skills_root, value) for value in values}
