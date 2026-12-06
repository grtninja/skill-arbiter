"""Validate STARFRAME overlays for enabled managed-plugin skills.

Managed plugin caches are immutable upstream evidence.  This module validates
that a repo-owned local overlay is present, source-hash bound, and admitted
before an upstream skill with a known local-policy gap is used.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import tomllib
from typing import Any, Iterable


REGISTRY_SCHEMA = "starframe.managed_plugin_overlay_registry.v1"
CONTRACT_SCHEMA = "starframe.plugin_overlay_evidence_contract.v1"

FORBIDDEN_OVERLAY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("approval_escalation", re.compile(r"sandbox_permissions|require_escalated", re.IGNORECASE)),
    ("legacy_hosted_model", re.compile(r"\bgpt-5\.(?:5|4|3|2)(?:[-.][A-Za-z0-9._-]+)?\b", re.IGNORECASE)),
    ("foreign_user_home", re.compile(r"(?:/Users/(?!Eddie\b)[A-Za-z0-9._-]+|C:\\Users\\(?!Eddie\\)[A-Za-z0-9._-]+)", re.IGNORECASE)),
)

REQUIRED_TRUE_FIELDS: tuple[str, ...] = (
    "windows_visible_artifact_required",
    "expert_verification_required",
    "operator_intent_acceptance_required",
    "no_model_text_only_acceptance",
    "managed_cache_immutable",
    "newest_operator_input_wins",
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"JSON root must be an object: {path}")
    return payload


def _load_name_file(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    return {line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}


def _frontmatter_name(path: Path) -> str:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if not lines or lines[0].strip() != "---":
        return ""
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if line.lower().startswith("name:"):
            return line.split(":", 1)[1].strip().strip('"').strip("'")
    return ""


def _enabled_plugins(config_path: Path) -> set[str]:
    with config_path.open("rb") as handle:
        config = tomllib.load(handle)
    enabled: set[str] = set()
    for key, value in (config.get("plugins") or {}).items():
        if isinstance(value, dict) and bool(value.get("enabled", True)):
            enabled.add(str(key))
    return enabled


def _safe_relative_path(value: str) -> Path:
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"managed-plugin source path must be relative and traversal-free: {value}")
    return path


def _contract_errors(contract: dict[str, Any], exposed_name: str) -> list[str]:
    errors: list[str] = []
    if contract.get("schema") != CONTRACT_SCHEMA:
        errors.append("contract_schema_invalid")
    names = contract.get("source_exposed_names")
    if not isinstance(names, list) or exposed_name not in {str(item) for item in names}:
        errors.append("contract_source_mapping_missing")
    task_types = contract.get("bounded_task_types")
    if not isinstance(task_types, list) or not [item for item in task_types if str(item).strip()]:
        errors.append("bounded_task_types_missing")
    endpoint = contract.get("endpoint_proof")
    if not isinstance(endpoint, dict) or endpoint.get("required") is not True:
        errors.append("endpoint_proof_not_required")
    elif not isinstance(endpoint.get("accepted_routes"), list) or not endpoint.get("accepted_routes"):
        errors.append("endpoint_routes_missing")
    for field in REQUIRED_TRUE_FIELDS:
        if contract.get(field) is not True:
            errors.append(f"contract_true_field_missing:{field}")
    forbidden = contract.get("forbidden_actions")
    if not isinstance(forbidden, list) or not forbidden:
        errors.append("forbidden_actions_missing")
    return errors


def validate_overlay_registry(
    *,
    registry_path: Path,
    skills_root: Path,
    plugin_cache: Path,
    config_path: Path,
    require_admitted_state: bool = True,
    required_exposed_names: Iterable[str] = (),
) -> dict[str, Any]:
    """Return a machine-readable validation report for one overlay registry."""

    registry_path = registry_path.resolve()
    skills_root = skills_root.resolve()
    plugin_cache = plugin_cache.resolve()
    config_path = config_path.resolve()
    registry = _load_json(registry_path)
    if registry.get("schema") != REGISTRY_SCHEMA:
        raise ValueError(f"unsupported overlay registry schema: {registry.get('schema')!r}")
    overlays = registry.get("overlays")
    if not isinstance(overlays, list):
        raise ValueError("overlay registry must contain an overlays list")

    enabled_plugins = _enabled_plugins(config_path)
    whitelist = _load_name_file(skills_root / ".whitelist.local")
    immutable = _load_name_file(skills_root / ".immutable.local")
    rows: list[dict[str, Any]] = []
    registered_names: set[str] = set()

    for index, raw in enumerate(overlays):
        errors: list[str] = []
        if not isinstance(raw, dict):
            rows.append({"index": index, "admitted": False, "errors": ["overlay_row_not_object"]})
            continue
        source = raw.get("source") if isinstance(raw.get("source"), dict) else {}
        exposed_name = str(source.get("exposed_name") or "").strip()
        plugin = str(source.get("plugin") or "").strip()
        marketplace = str(source.get("marketplace") or "").strip()
        expected_version = str(source.get("version") or "").strip()
        expected_sha = str(source.get("sha256") or "").strip().lower()
        overlay_skill = str(raw.get("overlay_skill") or "").strip()
        registered_names.add(exposed_name)

        try:
            relative_source = _safe_relative_path(str(source.get("relative_path") or ""))
        except ValueError:
            relative_source = Path("__invalid__")
            errors.append("source_relative_path_invalid")
        source_path = plugin_cache / relative_source
        source_exists = source_path.is_file()
        source_sha = _sha256(source_path) if source_exists else ""
        if not source_exists:
            errors.append("managed_source_missing")
        elif not expected_sha or source_sha != expected_sha:
            errors.append("managed_source_hash_drift")

        plugin_key = f"{plugin}@{marketplace}" if plugin and marketplace else ""
        plugin_enabled = plugin_key in enabled_plugins
        if not plugin_enabled:
            errors.append("source_plugin_not_enabled")
        if expected_version and expected_version not in relative_source.parts:
            errors.append("source_version_path_mismatch")

        overlay_dir = skills_root / overlay_skill
        overlay_md = overlay_dir / "SKILL.md"
        overlay_yaml = overlay_dir / "agents" / "openai.yaml"
        contract_path = overlay_dir / "references" / "evidence-contract.json"
        overlay_exists = overlay_md.is_file() and overlay_yaml.is_file() and contract_path.is_file()
        if not overlay_exists:
            errors.append("overlay_entrypoint_or_contract_missing")
            contract: dict[str, Any] = {}
        else:
            if _frontmatter_name(overlay_md) != overlay_skill:
                errors.append("overlay_frontmatter_name_mismatch")
            overlay_text = overlay_md.read_text(encoding="utf-8", errors="replace")
            for code, pattern in FORBIDDEN_OVERLAY_PATTERNS:
                if pattern.search(overlay_text):
                    errors.append(f"overlay_forbidden_pattern:{code}")
            try:
                contract = _load_json(contract_path)
            except (OSError, ValueError, json.JSONDecodeError):
                contract = {}
                errors.append("overlay_contract_invalid_json")
            errors.extend(_contract_errors(contract, exposed_name))

        whitelisted = overlay_skill in whitelist
        pinned_immutable = overlay_skill in immutable
        if require_admitted_state and not whitelisted:
            errors.append("overlay_not_whitelisted")
        if require_admitted_state and not pinned_immutable:
            errors.append("overlay_not_immutable")

        rows.append(
            {
                "source_exposed_name": exposed_name,
                "plugin_key": plugin_key,
                "plugin_enabled": plugin_enabled,
                "source_path": str(source_path),
                "source_exists": source_exists,
                "source_sha256": source_sha,
                "expected_source_sha256": expected_sha,
                "overlay_skill": overlay_skill,
                "overlay_path": str(overlay_dir),
                "overlay_exists": overlay_exists,
                "whitelisted": whitelisted,
                "immutable": pinned_immutable,
                "admitted": not errors,
                "errors": sorted(set(errors)),
            }
        )

    required = {str(item).strip() for item in required_exposed_names if str(item).strip()}
    missing_required = sorted(required - registered_names)
    failed_rows = [row for row in rows if not row.get("admitted")]
    return {
        "schema": "starframe.managed_plugin_overlay_validation.v1",
        "generated_at": _now(),
        "registry": str(registry_path),
        "registry_sha256": _sha256(registry_path),
        "skills_root": str(skills_root),
        "plugin_cache": str(plugin_cache),
        "config": str(config_path),
        "require_admitted_state": require_admitted_state,
        "required_exposed_names": sorted(required),
        "registered_exposed_names": sorted(registered_names),
        "missing_required_exposed_names": missing_required,
        "summary": {
            "overlay_mappings": len(rows),
            "admitted_mappings": len(rows) - len(failed_rows),
            "failed_mappings": len(failed_rows),
            "missing_required": len(missing_required),
        },
        "passed": not failed_rows and not missing_required,
        "rows": rows,
    }
