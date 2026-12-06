"""Compare private repo skill candidates with the live Windows skill inventory."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
from typing import Any, Iterable

import yaml


CORE_FRONTMATTER_KEYS = frozenset({"name", "description"})
SKIP_PARTS = frozenset({".git", ".stale", "__pycache__", "node_modules"})
SKIP_SUFFIXES = frozenset({".pyc", ".pyo"})

UNADMITTED_LIFECYCLE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "declares_candidate_requires_admission",
        re.compile(
            r"this skill is a\s+\*\*candidate\*\*[^\n\r]{0,240}"
            r"(?:must|needs to)\s+be\s+(?:audited\s+and\s+)?admitted",
            re.IGNORECASE,
        ),
    ),
    (
        "declares_not_active_until_admission",
        re.compile(
            r"not\s+active\s+until[^\n\r]{0,160}"
            r"(?:audit|admission|lockdown)",
            re.IGNORECASE,
        ),
    ),
    (
        "declares_candidate_do_not_install",
        re.compile(
            r"candidate\s+only[^\n\r]{0,160}do\s+not\s+install",
            re.IGNORECASE,
        ),
    ),
)


def _lifecycle_semantic_claims(skill_path: Path) -> list[str]:
    if not skill_path.is_file():
        return []
    text = skill_path.read_text(encoding="utf-8", errors="replace")
    return [
        code
        for code, pattern in UNADMITTED_LIFECYCLE_PATTERNS
        if pattern.search(text)
    ]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def frontmatter(path: Path) -> tuple[dict[str, str], list[str]]:
    errors: list[str] = []
    if not path.is_file():
        return {}, ["missing_skill_entrypoint"]
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, ["missing_frontmatter_start"]
    end_index = next((index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---"), None)
    if end_index is None:
        errors.append("missing_frontmatter_end")
        data: dict[str, str] = {}
    else:
        try:
            loaded = yaml.safe_load("\n".join(lines[1:end_index])) or {}
        except yaml.YAMLError:
            loaded = {}
            errors.append("frontmatter_yaml_invalid")
        if not isinstance(loaded, dict):
            errors.append("frontmatter_not_object")
            loaded = {}
        data = {str(key): str(value) if value is not None else "" for key, value in loaded.items()}
    for required in CORE_FRONTMATTER_KEYS:
        if not data.get(required):
            errors.append(f"missing_{required}")
    return data, sorted(set(errors))


def _tree_manifest(root: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not root.is_dir():
        return rows
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        relative = path.relative_to(root)
        if any(part in SKIP_PARTS for part in relative.parts) or path.suffix.lower() in SKIP_SUFFIXES:
            continue
        rows.append(
            {
                "relative_path": relative.as_posix(),
                "size": path.stat().st_size,
                "sha256": _sha256(path),
            }
        )
    return rows


def _load_names(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    return {line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}


def audit_candidate_live_parity(
    *, candidate_root: Path, live_root: Path, include_names: Iterable[str] = ()
) -> dict[str, Any]:
    """Return per-candidate install/admission parity and live-only inventory."""

    candidate_root = candidate_root.resolve()
    live_root = live_root.resolve()
    if not candidate_root.is_dir():
        raise ValueError(f"candidate root missing: {candidate_root}")
    if not live_root.is_dir():
        raise ValueError(f"live skills root missing: {live_root}")
    whitelist = _load_names(live_root / ".whitelist.local")
    immutable = _load_names(live_root / ".immutable.local")
    include = {str(name).strip() for name in include_names if str(name).strip()}

    candidate_dirs = sorted(
        (path for path in candidate_root.iterdir() if path.is_dir() and (path / "SKILL.md").is_file()),
        key=lambda path: path.name.lower(),
    )
    if include:
        candidate_dirs = [path for path in candidate_dirs if path.name in include]

    rows: list[dict[str, Any]] = []
    names_to_paths: dict[str, list[str]] = defaultdict(list)
    for candidate_dir in candidate_dirs:
        skill_path = candidate_dir / "SKILL.md"
        metadata, frontmatter_errors = frontmatter(skill_path)
        name = metadata.get("name") or candidate_dir.name
        names_to_paths[name].append(str(skill_path))
        candidate_manifest = _tree_manifest(candidate_dir)
        candidate_extra_keys = sorted(set(metadata) - CORE_FRONTMATTER_KEYS)
        live_dir = live_root / name
        live_skill = live_dir / "SKILL.md"
        live_present = live_skill.is_file()
        live_metadata, live_errors = frontmatter(live_skill) if live_present else ({}, [])
        live_manifest = _tree_manifest(live_dir) if live_present else []
        skill_hash_match = live_present and _sha256(skill_path) == _sha256(live_skill)
        tree_hash_match = live_present and candidate_manifest == live_manifest
        whitelisted = name in whitelist
        pinned_immutable = name in immutable
        candidate_errors = list(frontmatter_errors)
        lifecycle_semantic_claims = _lifecycle_semantic_claims(skill_path)
        if candidate_dir.name != name:
            candidate_errors.append("candidate_folder_name_mismatch")
        if live_present and live_metadata.get("name") != name:
            live_errors.append("live_frontmatter_name_mismatch")

        if candidate_errors:
            status = "broken_candidate"
        elif not live_present:
            status = "not_installed"
        elif live_errors:
            status = "broken_live_install"
        elif not tree_hash_match:
            status = "installed_drift_admitted" if whitelisted and pinned_immutable else "installed_drift_unadmitted"
        elif whitelisted and pinned_immutable:
            status = "installed_admitted"
        elif whitelisted:
            status = "installed_match_whitelist_only"
        elif pinned_immutable:
            status = "installed_match_immutable_only"
        else:
            status = "installed_match_not_admitted"

        deployment_state = "installed" if live_present else "not_installed"
        if whitelisted and pinned_immutable:
            admission_state = "admitted"
        elif whitelisted:
            admission_state = "whitelist_only"
        elif pinned_immutable:
            admission_state = "immutable_only"
        else:
            admission_state = "not_admitted"

        lifecycle_semantic_conflicts: list[str] = []
        if live_present and whitelisted and pinned_immutable and lifecycle_semantic_claims:
            lifecycle_semantic_conflicts.extend(
                f"installed_admitted_but_{claim}"
                for claim in lifecycle_semantic_claims
            )

        rows.append(
            {
                "candidate_folder": candidate_dir.name,
                "name": name,
                "source_stage": "repo_candidate_authoring_source",
                "deployment_state": deployment_state,
                "admission_state": admission_state,
                "candidate_path": str(candidate_dir),
                "candidate_skill_sha256": _sha256(skill_path),
                "candidate_file_count": len(candidate_manifest),
                "candidate_frontmatter_keys": sorted(metadata),
                "candidate_extra_frontmatter_keys": candidate_extra_keys,
                "candidate_agents_openai_yaml": (candidate_dir / "agents" / "openai.yaml").is_file(),
                "candidate_errors": sorted(set(candidate_errors)),
                "lifecycle_semantic_claims": lifecycle_semantic_claims,
                "lifecycle_semantic_conflicts": sorted(set(lifecycle_semantic_conflicts)),
                "live_path": str(live_dir),
                "live_present": live_present,
                "live_skill_sha256": _sha256(live_skill) if live_present else "",
                "live_file_count": len(live_manifest),
                "live_errors": sorted(set(live_errors)),
                "skill_hash_match": skill_hash_match,
                "tree_hash_match": tree_hash_match,
                "whitelisted": whitelisted,
                "immutable": pinned_immutable,
                "status": status,
            }
        )

    candidate_names = {row["name"] for row in rows}
    live_rows: list[dict[str, Any]] = []
    for path in sorted(live_root.rglob("SKILL.md")):
        relative = path.relative_to(live_root)
        if any(part in SKIP_PARTS for part in relative.parts):
            continue
        metadata, errors = frontmatter(path)
        name = metadata.get("name") or path.parent.name
        live_rows.append(
            {
                "name": name,
                "path": str(path),
                "relative_path": relative.as_posix(),
                "sha256": _sha256(path),
                "repo_candidate_present": name in candidate_names,
                "frontmatter_errors": errors,
            }
        )
    duplicate_candidates = [
        {"name": name, "paths": paths}
        for name, paths in sorted(names_to_paths.items())
        if len(paths) > 1
    ]
    status_counts: dict[str, int] = defaultdict(int)
    for row in rows:
        status_counts[row["status"]] += 1
    return {
        "schema": "starframe.repo_candidate_live_parity.v1",
        "generated_at": _now(),
        "candidate_root": str(candidate_root),
        "live_root": str(live_root),
        "summary": {
            "candidate_skills": len(rows),
            "live_skill_entrypoints": len(live_rows),
            "candidate_duplicate_names": len(duplicate_candidates),
            "live_only_entrypoints": sum(1 for row in live_rows if not row["repo_candidate_present"]),
            "missing_agents_openai_yaml": sum(1 for row in rows if not row["candidate_agents_openai_yaml"]),
            "additive_frontmatter_candidates": sum(1 for row in rows if row["candidate_extra_frontmatter_keys"]),
            "lifecycle_semantic_conflicts": sum(
                1 for row in rows if row["lifecycle_semantic_conflicts"]
            ),
            "status_counts": dict(sorted(status_counts.items())),
        },
        "candidate_duplicate_names": duplicate_candidates,
        "candidates": rows,
        "live_skills": live_rows,
    }
