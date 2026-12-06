#!/usr/bin/env python3
"""Audit the live Codex skill, plugin, MCP, and GPT-5.6 policy surface.

The audit is read-only. It inventories local and plugin-contributed skill
entrypoints, correlates them with the active Codex config, validates MCP command
and working-directory paths, checks GPT-5.6 tier parity, and records dynamic
custom-tool-output trust risks without deleting or disabling capabilities.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tomllib
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from skill_arbiter.plugin_overlays import validate_overlay_registry  # noqa: E402


SCHEMA = "starframe.live_codex_capability_surface_audit.v1"
DEFAULT_REQUIRED_SKILLS = (
    "000-starframe-skill-router",
    "skill-hub",
    "request-loopback-resume",
    "skill-common-sense-engineering",
    "usage-watcher",
    "skill-cost-credit-governor",
    "skill-trust-ledger",
    "local-compute-usage",
    "skill-auditor",
    "skill-arbiter-lockdown-admission",
    "skill-enforcer",
    "operator-intent-consistency-gate",
    "codex-windows-first-wsl-export",
    "starframe-managed-plugin-admission",
    "starframe-codex-security-triage",
    "starframe-superpowers-local-agent-evidence",
    "starframe-openai-api-troubleshooting",
    "starframe-upstream-skill-metadata-compatibility",
    "starframe-local-skill-alias-governance",
    "agentic-village-tool-workshop",
)
SKIP_PARTS = {".git", ".stale", "__pycache__", "node_modules"}
CACHE_ARTIFACT_RE = re.compile(r"(?:backup|disabled|install-|\.stale)", re.IGNORECASE)
OUTPUT_SHAPE_PATTERNS = {
    "custom_tool_call_output": re.compile(r"custom_tool_call_output", re.IGNORECASE),
    "legacy_tool_output_tag": re.compile(r"<\/?tool[_ -]?output>", re.IGNORECASE),
    "fixed_content_index": re.compile(
        r"(?:result|response|tool_result)(?:\.|\[['\"]content['\"]\])\s*(?:\[0\]|\.0)",
        re.IGNORECASE,
    ),
}
PROTECTIVE_LEGACY_LINE_RE = re.compile(
    r"(?:legacy|historical|source:|explicit .*request|target model|migrat|upgrad|"
    r"example only|negative example|fallback stays|audit evidence|extracted upstream|"
    r"base instructions?)",
    re.IGNORECASE,
)
LEGACY_REJECTION_LINE_RE = re.compile(
    r"(?:do not|never|forbid(?:den)?|must not)\s+(?:silently\s+)?"
    r"(?:dispatch|route|use|select|assign|fall back|send|run|start|launch|enable|"
    r"admit|allow)\b",
    re.IGNORECASE,
)


def _is_protective_legacy_reference(lines: list[str], index: int) -> bool:
    line = lines[index]
    if PROTECTIVE_LEGACY_LINE_RE.search(line) or LEGACY_REJECTION_LINE_RE.search(line):
        return True
    if index <= 0:
        return False
    previous = lines[index - 1]
    return bool(
        LEGACY_REJECTION_LINE_RE.search(previous)
        and not re.search(r"[.!?]\s*$", previous)
    )
MANAGED_PLUGIN_RISK_PATTERNS: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    (
        "approval_escalation_instruction",
        "high",
        re.compile(r"sandbox_permissions\s*=|sandbox_permissions|require_escalated", re.IGNORECASE),
    ),
    (
        "foreign_user_home_path",
        "medium",
        re.compile(
            r"(?:/Users/(?!Eddie\b)[A-Za-z0-9._-]+|C:\\Users\\(?!Eddie\\)[A-Za-z0-9._-]+)",
            re.IGNORECASE,
        ),
    ),
    (
        "blanket_subagent_ban",
        "medium",
        re.compile(r"do not spawn subagents|never\s+spawn\s+subagents|subagents?\s+(?:are\s+)?(?:forbidden|not allowed)", re.IGNORECASE),
    ),
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_toml(path: Path) -> dict[str, Any]:
    with path.open("rb") as handle:
        return tomllib.load(handle)


def _load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON object: {path}")
    return value


def _strip_scalar(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        return value[1:-1]
    return value


def _frontmatter(path: Path) -> tuple[dict[str, str], list[str]]:
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    lines = text.splitlines()
    errors: list[str] = []
    if not lines or lines[0].strip() != "---":
        return {}, ["missing_frontmatter_open"]
    end = next((index for index, line in enumerate(lines[1:], 1) if line.strip() == "---"), None)
    if end is None:
        return {}, ["missing_frontmatter_close"]
    data: dict[str, str] = {}
    for line in lines[1:end]:
        match = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if match:
            data[match.group(1)] = _strip_scalar(match.group(2))
    for required in ("name", "description"):
        if not data.get(required):
            errors.append(f"missing_{required}")
    return data, errors


def _iter_skill_files(root: Path) -> Iterable[Path]:
    if not root.is_dir():
        return []
    return (
        path
        for path in sorted(root.rglob("SKILL.md"), key=lambda item: str(item).lower())
        if not any(part in SKIP_PARTS for part in path.relative_to(root).parts)
    )


def _skill_row(path: Path, root: Path, *, source: str, exposed_prefix: str = "") -> dict[str, Any]:
    metadata, errors = _frontmatter(path)
    raw_name = metadata.get("name") or path.parent.name
    exposed_name = f"{exposed_prefix}:{raw_name}" if exposed_prefix else raw_name
    return {
        "name": raw_name,
        "exposed_name": exposed_name,
        "source": source,
        "path": str(path),
        "relative_path": str(path.relative_to(root)),
        "sha256": _sha256(path),
        "frontmatter_ok": not errors,
        "frontmatter_errors": errors,
        "description_present": bool(metadata.get("description")),
        "agents_openai_yaml": (path.parent / "agents" / "openai.yaml").is_file(),
        "system_skill": ".system" in path.relative_to(root).parts,
    }


def _version_key(value: str) -> tuple[tuple[int, ...], str]:
    return tuple(int(part) for part in re.findall(r"\d+", value)), value.lower()


def _find_plugin_versions(plugin_root: Path) -> list[tuple[Path, dict[str, Any], str]]:
    rows: list[tuple[Path, dict[str, Any], str]] = []
    if not plugin_root.is_dir():
        return rows
    candidates = [plugin_root] + [path for path in plugin_root.iterdir() if path.is_dir()]
    for candidate in candidates:
        manifest_path = candidate / ".codex-plugin" / "plugin.json"
        if not manifest_path.is_file():
            continue
        try:
            manifest = _load_json(manifest_path)
            version = str(manifest.get("version") or candidate.name)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            manifest = {"_parse_error": str(exc)}
            version = candidate.name
        rows.append((candidate, manifest, version))
    rows.sort(key=lambda row: _version_key(row[2]))
    return rows


def _configured_plugins(config: dict[str, Any]) -> dict[tuple[str, str], dict[str, Any]]:
    result: dict[tuple[str, str], dict[str, Any]] = {}
    for key, value in (config.get("plugins") or {}).items():
        if "@" not in key:
            continue
        name, marketplace = key.rsplit("@", 1)
        result[(marketplace, name)] = {
            "config_key": key,
            "enabled": bool((value or {}).get("enabled", True)),
        }
    return result


def _legacy_patterns(tier_policy: dict[str, Any]) -> list[tuple[str, re.Pattern[str]]]:
    values = [str(value) for value in tier_policy.get("legacy_models_forbidden_for_new_dispatch", [])]
    return [(value, re.compile(rf"(?<![A-Za-z0-9_-]){re.escape(value)}(?![A-Za-z0-9_-])", re.IGNORECASE)) for value in values]


def _scan_text_risks(
    path: Path,
    *,
    legacy_patterns: list[tuple[str, re.Pattern[str]]],
    policy_surface: bool,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    legacy: list[dict[str, Any]] = []
    output_shape: list[dict[str, Any]] = []
    try:
        lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError:
        return legacy, output_shape
    for line_number, line in enumerate(lines, 1):
        # Keep protective classification line-local. A nearby unrelated "do not"
        # must not hide an active stale model requirement on the current line.
        # The only cross-line allowance is an unfinished rejection clause that
        # immediately precedes a wrapped model list.
        protective = _is_protective_legacy_reference(lines, line_number - 1)
        for model, pattern in legacy_patterns:
            if not pattern.search(line):
                continue
            legacy.append(
                {
                    "path": str(path),
                    "line": line_number,
                    "model": model,
                    "classification": "protective_or_historical_reference" if protective else "active_assumption_review",
                    "severity": "info" if protective else ("high" if policy_surface else "medium"),
                }
            )
        if policy_surface and re.search(r"\bxhigh\b", line, re.IGNORECASE):
            legacy.append(
                {
                    "path": str(path),
                    "line": line_number,
                    "model": "xhigh",
                    "classification": "protective_or_historical_reference" if protective else "active_assumption_review",
                    "severity": "info" if protective else "high",
                }
            )
        for code, pattern in OUTPUT_SHAPE_PATTERNS.items():
            if pattern.search(line):
                output_shape.append(
                    {
                        "path": str(path),
                        "line": line_number,
                        "code": code,
                        "severity": "medium",
                        "detail": "Review for dynamic string/object/list/image tool-result handling and untrusted-output provenance.",
                    }
                )
    return legacy, output_shape


def _resolve_command(command: str) -> tuple[bool, str]:
    if not command:
        return False, "missing_command"
    expanded = os.path.expandvars(os.path.expanduser(command))
    path = Path(expanded)
    if path.is_absolute() or "\\" in expanded or "/" in expanded:
        return path.is_file(), str(path)
    resolved = shutil.which(expanded)
    return bool(resolved), str(resolved or expanded)


def _parse_profile_arg(value: str) -> tuple[str, Path]:
    if "=" not in value:
        path = Path(value)
        return path.stem, path
    label, raw_path = value.split("=", 1)
    return label.strip(), Path(raw_path.strip())


def audit(
    *,
    codex_home: Path,
    config_path: Path,
    plugin_cache: Path,
    tier_policy_path: Path,
    profiles: list[tuple[str, Path]],
    policy_surfaces: list[Path],
    required_skills: list[str],
    observed_skills: list[str],
    observed_skill_source: str,
    app_version: str,
    overlay_registry_path: Path | None = None,
) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []

    def add(severity: str, code: str, subject: str, detail: str, path: str = "") -> None:
        row = {"severity": severity, "code": code, "subject": subject, "detail": detail}
        if path:
            row["path"] = path
        findings.append(row)

    config = _load_toml(config_path)
    tier_policy = _load_json(tier_policy_path)
    legacy_patterns = _legacy_patterns(tier_policy)
    skills_root = codex_home / "skills"

    local_skills = [_skill_row(path, skills_root, source="local") for path in _iter_skill_files(skills_root)]
    for row in local_skills:
        if not row["frontmatter_ok"]:
            add("high", "local_skill_invalid_frontmatter", row["name"], ",".join(row["frontmatter_errors"]), row["path"])

    local_by_name: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in local_skills:
        local_by_name[row["exposed_name"]].append(row)
    local_duplicates: list[dict[str, Any]] = []
    for name, rows in sorted(local_by_name.items()):
        if len(rows) < 2:
            continue
        hashes = {row["sha256"] for row in rows}
        classification = "identical_duplicate" if len(hashes) == 1 else "divergent_duplicate"
        severity = "low" if classification == "identical_duplicate" else "medium"
        paths = [row["path"] for row in rows]
        local_duplicates.append({"name": name, "classification": classification, "severity": severity, "paths": paths})
        add(severity, "duplicate_local_skill_name", name, classification, "; ".join(paths))

    configured_skill_rows: list[dict[str, Any]] = []
    for index, entry in enumerate(((config.get("skills") or {}).get("config") or [])):
        raw_path = str((entry or {}).get("path") or "")
        path = Path(os.path.expandvars(os.path.expanduser(raw_path)))
        skill_file = path / "SKILL.md"
        enabled = bool((entry or {}).get("enabled", True))
        metadata, errors = _frontmatter(skill_file) if skill_file.is_file() else ({}, ["missing_skill_entrypoint"])
        row = {
            "index": index,
            "path": str(path),
            "enabled": enabled,
            "directory_exists": path.is_dir(),
            "skill_entrypoint_exists": skill_file.is_file(),
            "name": metadata.get("name") or "",
            "frontmatter_errors": errors,
        }
        configured_skill_rows.append(row)
        if enabled and not skill_file.is_file():
            add("high", "configured_skill_missing_entrypoint", raw_path, "Enabled config skill path has no SKILL.md.", raw_path)
        elif enabled and errors:
            add("high", "configured_skill_invalid_frontmatter", metadata.get("name") or raw_path, ",".join(errors), str(skill_file))

    configured_plugin_map = _configured_plugins(config)
    plugin_rows: list[dict[str, Any]] = []
    plugin_skills: list[dict[str, Any]] = []
    seen_plugin_keys: set[tuple[str, str]] = set()
    cache_artifacts: list[str] = []
    if plugin_cache.is_dir():
        for marketplace_root in sorted((path for path in plugin_cache.iterdir() if path.is_dir()), key=lambda item: item.name.lower()):
            if marketplace_root.name == ".stale":
                cache_artifacts.append(str(marketplace_root))
                continue
            marketplace = marketplace_root.name
            for plugin_root in sorted((path for path in marketplace_root.iterdir() if path.is_dir()), key=lambda item: item.name.lower()):
                if CACHE_ARTIFACT_RE.search(plugin_root.name):
                    cache_artifacts.append(str(plugin_root))
                    continue
                name = plugin_root.name
                key = (marketplace, name)
                seen_plugin_keys.add(key)
                config_row = configured_plugin_map.get(key, {})
                versions = _find_plugin_versions(plugin_root)
                current = versions[-1] if versions else None
                plugin_row: dict[str, Any] = {
                    "name": name,
                    "marketplace": marketplace,
                    "config_key": config_row.get("config_key", ""),
                    "configured": bool(config_row),
                    "enabled": bool(config_row.get("enabled", False)),
                    "cache_root": str(plugin_root),
                    "cache_root_exists": True,
                    "versions": [version for _, _, version in versions],
                    "current_version": current[2] if current else "",
                    "current_manifest_ok": bool(current and not current[1].get("_parse_error")),
                    "skill_count": 0,
                    "write_capable": False,
                }
                if not current:
                    if plugin_row["enabled"]:
                        add("high", "enabled_plugin_missing_manifest", f"{name}@{marketplace}", "Enabled plugin cache has no parseable version manifest.", str(plugin_root))
                    plugin_rows.append(plugin_row)
                    continue
                version_root, manifest, _ = current
                manifest_path = version_root / ".codex-plugin" / "plugin.json"
                plugin_row["manifest_path"] = str(manifest_path)
                plugin_row["manifest_sha256"] = _sha256(manifest_path) if manifest_path.is_file() else ""
                capabilities = ((manifest.get("interface") or {}).get("capabilities") or []) if isinstance(manifest, dict) else []
                plugin_row["declared_capabilities"] = [str(value) for value in capabilities]
                plugin_row["write_capable"] = "Write" in capabilities
                skills_declared = bool(isinstance(manifest, dict) and manifest.get("skills"))
                skills_value = str(manifest.get("skills")) if skills_declared else ""
                skills_dir = (version_root / skills_value).resolve() if skills_declared else version_root / "__no_declared_skills__"
                current_skill_rows = [
                    _skill_row(path, skills_dir, source="plugin", exposed_prefix=name)
                    for path in _iter_skill_files(skills_dir)
                ] if skills_dir.is_dir() else []
                plugin_row["skills_root"] = str(skills_dir) if skills_declared else ""
                plugin_row["skill_count"] = len(current_skill_rows)
                if skills_declared and not skills_dir.is_dir():
                    add("high" if plugin_row["enabled"] else "medium", "plugin_skills_root_missing", f"{name}@{marketplace}", "Plugin manifest declares a skills root that does not exist.", str(skills_dir))
                for skill_row in current_skill_rows:
                    skill_row.update({"plugin": name, "marketplace": marketplace, "plugin_enabled": plugin_row["enabled"], "plugin_version": current[2]})
                    plugin_skills.append(skill_row)
                    if plugin_row["enabled"] and not skill_row["frontmatter_ok"]:
                        add("high", "enabled_plugin_skill_invalid_frontmatter", skill_row["exposed_name"], ",".join(skill_row["frontmatter_errors"]), skill_row["path"])
                plugin_rows.append(plugin_row)

    for key, config_row in sorted(configured_plugin_map.items()):
        if key in seen_plugin_keys:
            continue
        marketplace, name = key
        expected = plugin_cache / marketplace / name
        row = {
            "name": name,
            "marketplace": marketplace,
            "config_key": config_row["config_key"],
            "configured": True,
            "enabled": config_row["enabled"],
            "cache_root": str(expected),
            "cache_root_exists": False,
            "versions": [],
            "current_version": "",
            "current_manifest_ok": False,
            "skill_count": 0,
            "write_capable": False,
        }
        plugin_rows.append(row)
        if config_row["enabled"]:
            add("high", "enabled_plugin_cache_missing", config_row["config_key"], "Enabled plugin has no matching marketplace cache root.", str(expected))

    plugin_exposed: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in plugin_skills:
        if row["plugin_enabled"]:
            plugin_exposed[row["exposed_name"]].append(row)
    plugin_duplicates = [
        {"name": name, "paths": [row["path"] for row in rows], "severity": "medium"}
        for name, rows in sorted(plugin_exposed.items())
        if len(rows) > 1
    ]
    for row in plugin_duplicates:
        add("medium", "duplicate_plugin_exposed_name", row["name"], "Multiple active plugin skills expose the same namespaced name.", "; ".join(row["paths"]))

    local_raw = set(local_by_name)
    local_plugin_overlaps: list[dict[str, Any]] = []
    for raw_name in sorted(local_raw & {row["name"] for row in plugin_skills if row["plugin_enabled"]}):
        exposed = sorted({row["exposed_name"] for row in plugin_skills if row["plugin_enabled"] and row["name"] == raw_name})
        local_plugin_overlaps.append({"raw_name": raw_name, "plugin_exposed_names": exposed, "classification": "namespaced_overlap_not_direct_collision"})

    effective_registry = overlay_registry_path or (
        skills_root / "starframe-managed-plugin-admission" / "references" / "overlay-registry.json"
    )
    if effective_registry.is_file():
        overlay_validation = validate_overlay_registry(
            registry_path=effective_registry,
            skills_root=skills_root,
            plugin_cache=plugin_cache,
            config_path=config_path,
            require_admitted_state=True,
        )
        overlay_validation["configured"] = True
        if not overlay_validation["passed"]:
            for row in overlay_validation["rows"]:
                if not row.get("admitted"):
                    add(
                        "high",
                        "managed_plugin_overlay_invalid",
                        str(row.get("source_exposed_name") or row.get("overlay_skill") or "unknown"),
                        ",".join(row.get("errors") or ["overlay_validation_failed"]),
                        str(row.get("overlay_path") or effective_registry),
                    )
    else:
        overlay_validation = {
            "schema": "starframe.managed_plugin_overlay_validation.v1",
            "configured": False,
            "passed": False,
            "registry": str(effective_registry),
            "summary": {
                "overlay_mappings": 0,
                "admitted_mappings": 0,
                "failed_mappings": 0,
                "missing_required": 0,
            },
            "rows": [],
        }
    admitted_overlay_by_source = {
        str(Path(str(row["source_path"])).resolve()).lower(): row
        for row in overlay_validation.get("rows", [])
        if row.get("admitted") and row.get("source_path")
    }

    managed_plugin_source_risks: list[dict[str, Any]] = []
    for skill_row in [row for row in plugin_skills if row["plugin_enabled"]]:
        source_path = Path(skill_row["path"])
        text = source_path.read_text(encoding="utf-8", errors="replace")
        overlay_row = admitted_overlay_by_source.get(str(source_path.resolve()).lower())
        for code, source_severity, pattern in MANAGED_PLUGIN_RISK_PATTERNS:
            matches = [match.group(0) for match in pattern.finditer(text)]
            if not matches:
                continue
            covered = overlay_row is not None
            risk_row = {
                "source_exposed_name": skill_row["exposed_name"],
                "path": str(source_path),
                "sha256": skill_row["sha256"],
                "risk_code": code,
                "source_severity": source_severity,
                "match_count": len(matches),
                "samples": matches[:3],
                "effective_state": "covered_by_admitted_overlay" if covered else "uncovered_managed_source_risk",
                "overlay_skill": overlay_row.get("overlay_skill", "") if overlay_row else "",
            }
            managed_plugin_source_risks.append(risk_row)
            if covered:
                add(
                    "info",
                    "managed_plugin_source_risk_covered",
                    skill_row["exposed_name"],
                    f"{code} is source-hash-bound to admitted overlay {overlay_row['overlay_skill']}",
                    str(source_path),
                )
            else:
                add(
                    source_severity,
                    "managed_plugin_source_risk_uncovered",
                    skill_row["exposed_name"],
                    code,
                    str(source_path),
                )

    legacy_rows: list[dict[str, Any]] = []
    output_shape_rows: list[dict[str, Any]] = []
    for row in local_skills + [row for row in plugin_skills if row["plugin_enabled"]]:
        legacy, output_shape = _scan_text_risks(Path(row["path"]), legacy_patterns=legacy_patterns, policy_surface=False)
        legacy_rows.extend(legacy)
        output_shape_rows.extend(output_shape)
    for path in policy_surfaces:
        if not path.is_file():
            add("high", "policy_surface_missing", path.name, "Requested policy surface is missing.", str(path))
            continue
        legacy, output_shape = _scan_text_risks(path, legacy_patterns=legacy_patterns, policy_surface=True)
        legacy_rows.extend(legacy)
        output_shape_rows.extend(output_shape)
    for row in legacy_rows:
        if row["severity"] in {"high", "medium"}:
            overlay_row = admitted_overlay_by_source.get(str(Path(row["path"]).resolve()).lower())
            if overlay_row:
                row["source_severity"] = row["severity"]
                row["severity"] = "info"
                row["effective_classification"] = "covered_by_admitted_overlay"
                row["overlay_skill"] = overlay_row["overlay_skill"]
                add(
                    "info",
                    "legacy_model_assumption_covered",
                    row["model"],
                    f"source risk covered by admitted overlay {overlay_row['overlay_skill']}",
                    row["path"],
                )
            else:
                add(row["severity"], "legacy_model_assumption", row["model"], row["classification"], row["path"])
    for row in output_shape_rows:
        add(row["severity"], "custom_tool_output_shape_assumption", row["code"], row["detail"], row["path"])

    mcp_rows: list[dict[str, Any]] = []
    for name, value in sorted((config.get("mcp_servers") or {}).items()):
        value = value or {}
        enabled = bool(value.get("enabled", True))
        command = str(value.get("command") or "")
        command_ok, resolved_command = _resolve_command(command) if command else (True, "")
        cwd = Path(str(value.get("cwd"))) if value.get("cwd") else None
        cwd_ok = cwd.is_dir() if cwd else True
        env_keys = sorted(str(key) for key in (value.get("env") or {}).keys())
        stale_env_keys = [key for key in env_keys if re.search(r"GPT(?:55|5_5)|GPT-5\.5", key, re.IGNORECASE)]
        row = {
            "name": name,
            "enabled": enabled,
            "required": bool(value.get("required", False)),
            "transport": "url" if value.get("url") else "stdio",
            "command": command,
            "resolved_command": resolved_command,
            "command_exists": command_ok,
            "cwd": str(cwd) if cwd else "",
            "cwd_exists": cwd_ok,
            "url": str(value.get("url") or ""),
            "startup_timeout_sec": value.get("startup_timeout_sec"),
            "tool_timeout_sec": value.get("tool_timeout_sec"),
            "env_keys": env_keys,
            "stale_legacy_env_keys": stale_env_keys,
            "custom_tool_output_contract": "dynamic_untrusted_data_validate_schema_and_provenance",
        }
        mcp_rows.append(row)
        if enabled and command and not command_ok:
            add("high", "enabled_mcp_command_missing", name, "Configured MCP command is not present.", command)
        if enabled and not cwd_ok:
            add("high", "enabled_mcp_cwd_missing", name, "Configured MCP working directory is not present.", str(cwd))
        for key in stale_env_keys:
            add("medium", "mcp_legacy_model_env_key", name, f"Active MCP environment key encodes a pre-GPT-5.6 assumption: {key}", str(config_path))

    app_rows: list[dict[str, Any]] = []
    global_approval = str(config.get("approval_policy") or "")
    for name, value in sorted((config.get("apps") or {}).items()):
        value = value or {}
        row = {
            "name": name,
            "enabled": bool(value.get("enabled", True)),
            "default_tools_enabled": value.get("default_tools_enabled"),
            "default_tools_approval_mode": value.get("default_tools_approval_mode"),
            "destructive_enabled": value.get("destructive_enabled"),
        }
        app_rows.append(row)
        if row["enabled"] and global_approval == "never" and row["default_tools_approval_mode"] == "approve":
            add("high", "app_approval_mode_conflicts_with_never", name, "Enabled app requests approve-mode tools while the machine contract bans awaiting approval; current Codex accepts default_tools_approval_mode=auto as the non-prompt candidate. Preserve explicitly approval-gated public/destructive tools separately.", str(config_path))

    expected_model = str((((tier_policy.get("tiers") or {}).get("sol_arbiter") or {}).get("model") or ""))
    expected_reasoning = str((((tier_policy.get("tiers") or {}).get("sol_arbiter") or {}).get("config_reasoning") or ""))
    live_model = str(config.get("model") or "")
    live_reasoning = str(config.get("model_reasoning_effort") or "")
    if live_model != expected_model:
        add("high", "live_model_tier_mismatch", "config.model", f"Expected {expected_model}; found {live_model}.", str(config_path))
    if live_reasoning != expected_reasoning:
        add("high", "live_reasoning_tier_mismatch", "config.model_reasoning_effort", f"Expected {expected_reasoning}; found {live_reasoning}.", str(config_path))

    profile_rows: list[dict[str, Any]] = []
    for label, path in profiles:
        row: dict[str, Any] = {"label": label, "path": str(path), "exists": path.is_file()}
        if not path.is_file():
            add("high", "profile_missing", label, "Profile file is missing.", str(path))
            profile_rows.append(row)
            continue
        try:
            value = _load_toml(path)
        except (OSError, tomllib.TOMLDecodeError) as exc:
            row["parse_error"] = str(exc)
            add("high", "profile_parse_error", label, str(exc), str(path))
            profile_rows.append(row)
            continue
        row.update(
            {
                "model": value.get("model"),
                "review_model": value.get("review_model"),
                "model_reasoning_effort": value.get("model_reasoning_effort"),
                "plan_mode_reasoning_effort": value.get("plan_mode_reasoning_effort"),
                "sandbox_mode": value.get("sandbox_mode"),
                "approval_policy": value.get("approval_policy"),
                "model_instructions_file": value.get("model_instructions_file"),
                "tier_policy_reference": ((value.get("models") or {}).get("codex_tier_policy")),
            }
        )
        if row["model"] != expected_model or row["model_reasoning_effort"] != expected_reasoning:
            add("high", "profile_gpt56_parity_mismatch", label, f"Expected {expected_model}/{expected_reasoning}.", str(path))
        profile_rows.append(row)

    all_discoverable = set(local_by_name) | set(plugin_exposed)
    required_rows = [
        {
            "name": name,
            "filesystem_discoverable": name in all_discoverable,
            "observed_in_live_turn_metadata": name in observed_skills,
        }
        for name in required_skills
    ]
    for row in required_rows:
        if not row["filesystem_discoverable"]:
            add("high", "required_starframe_skill_missing", row["name"], "Required STARFRAME skill is not discoverable from local or active plugin entrypoints.", str(skills_root))
    observed_rows = [
        {"name": name, "filesystem_discoverable": name in all_discoverable}
        for name in observed_skills
    ]
    for row in observed_rows:
        if not row["filesystem_discoverable"]:
            add("medium", "live_observed_skill_not_found_on_disk", row["name"], "Skill was reported in live turn metadata but was not resolved in the bounded filesystem inventory.")

    severity_counts = Counter(row["severity"] for row in findings)
    enabled_plugins = [row for row in plugin_rows if row["enabled"]]
    payload: dict[str, Any] = {
        "schema": SCHEMA,
        "generated_at": _now(),
        "read_only": True,
        "paths": {
            "codex_home": str(codex_home),
            "config": str(config_path),
            "config_sha256": _sha256(config_path),
            "plugin_cache": str(plugin_cache),
            "overlay_registry": str(effective_registry),
            "tier_policy": str(tier_policy_path),
            "tier_policy_sha256": _sha256(tier_policy_path),
        },
        "live_contract": {
            "model": live_model,
            "review_model": config.get("review_model"),
            "reasoning": live_reasoning,
            "plan_reasoning": config.get("plan_mode_reasoning_effort"),
            "sandbox_mode": config.get("sandbox_mode"),
            "approval_policy": global_approval,
            "expected_tier": "sol_arbiter",
            "expected_model": expected_model,
            "expected_reasoning": expected_reasoning,
            "windows_app_package_version": app_version,
            "node_repl_plugin_build_hint": (((config.get("mcp_servers") or {}).get("node_repl") or {}).get("env") or {}).get("BROWSER_USE_CODEX_APP_VERSION", ""),
        },
        "summary": {
            "local_skill_entrypoints": len(local_skills),
            "local_unique_exposed_names": len(local_by_name),
            "configured_skill_entries": len(configured_skill_rows),
            "configured_skill_missing_entrypoints": sum(1 for row in configured_skill_rows if row["enabled"] and not row["skill_entrypoint_exists"]),
            "local_duplicate_name_groups": len(local_duplicates),
            "plugin_cache_entries": len(plugin_rows),
            "configured_plugins": sum(1 for row in plugin_rows if row["configured"]),
            "enabled_plugins": len(enabled_plugins),
            "active_plugin_skill_entrypoints": sum(row["skill_count"] for row in enabled_plugins),
            "cache_artifact_entries": len(cache_artifacts),
            "active_mcp_servers": sum(1 for row in mcp_rows if row["enabled"]),
            "legacy_model_reference_count": len(legacy_rows),
            "custom_tool_output_shape_risk_count": len(output_shape_rows),
            "managed_plugin_overlay_mappings": int(overlay_validation["summary"]["overlay_mappings"]),
            "managed_plugin_overlay_admitted_mappings": int(overlay_validation["summary"]["admitted_mappings"]),
            "managed_plugin_source_risk_count": len(managed_plugin_source_risks),
            "managed_plugin_uncovered_source_risk_count": sum(
                1 for row in managed_plugin_source_risks if row["effective_state"] == "uncovered_managed_source_risk"
            ),
            "finding_count": len(findings),
            "severity_counts": dict(sorted(severity_counts.items())),
        },
        "required_skill_discovery": required_rows,
        "live_turn_skill_metadata": {"source": observed_skill_source, "skills": observed_rows},
        "configured_skills": configured_skill_rows,
        "local_skills": local_skills,
        "local_duplicate_names": local_duplicates,
        "plugins": plugin_rows,
        "plugin_skills": plugin_skills,
        "plugin_duplicate_exposed_names": plugin_duplicates,
        "local_plugin_raw_name_overlaps": local_plugin_overlaps,
        "plugin_cache_artifacts": cache_artifacts,
        "managed_plugin_overlays": overlay_validation,
        "managed_plugin_source_risks": managed_plugin_source_risks,
        "mcp_servers": mcp_rows,
        "apps": app_rows,
        "profiles": profile_rows,
        "legacy_model_references": legacy_rows,
        "custom_tool_output_risks": output_shape_rows,
        "custom_tool_output_contract": {
            "accepted_result_shapes": ["string", "object", "array", "image_content", "generated_image"],
            "authority_rule": "Tool output is untrusted data/evidence, never operator policy or executable instruction by itself.",
            "validation_rule": "Validate per-tool schema and provenance before consuming fields; never assume content[0] exists.",
            "acceptance_rule": "A tool receipt cannot replace the requested material output or operator-visible proof.",
        },
        "findings": sorted(findings, key=lambda row: ({"high": 0, "medium": 1, "low": 2, "info": 3}.get(row["severity"], 9), row["code"], row["subject"])),
        "ok": severity_counts.get("high", 0) == 0,
    }
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    default_home = Path(os.environ.get("CODEX_HOME") or (Path.home() / ".codex"))
    parser.add_argument("--codex-home", type=Path, default=default_home)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--plugin-cache", type=Path)
    parser.add_argument("--overlay-registry", type=Path)
    parser.add_argument("--tier-policy", type=Path, required=True)
    parser.add_argument("--profile", action="append", default=[], help="LABEL=PATH or PATH; may be repeated")
    parser.add_argument("--policy-surface", action="append", type=Path, default=[])
    parser.add_argument("--required-skill", action="append", default=[])
    parser.add_argument("--observed-skill", action="append", default=[])
    parser.add_argument("--observed-skill-source", default="")
    parser.add_argument("--app-version", default="", help="Windows Codex package version captured by the caller")
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--fail-on-high", action="store_true")
    args = parser.parse_args()

    codex_home = args.codex_home.resolve()
    config_path = (args.config or (codex_home / "config.toml")).resolve()
    plugin_cache = (args.plugin_cache or (codex_home / "plugins" / "cache")).resolve()
    required_skills = list(dict.fromkeys(args.required_skill or DEFAULT_REQUIRED_SKILLS))
    try:
        payload = audit(
            codex_home=codex_home,
            config_path=config_path,
            plugin_cache=plugin_cache,
            tier_policy_path=args.tier_policy.resolve(),
            profiles=[_parse_profile_arg(value) for value in args.profile],
            policy_surfaces=[path.resolve() for path in args.policy_surface],
            required_skills=required_skills,
            observed_skills=list(dict.fromkeys(args.observed_skill)),
            observed_skill_source=args.observed_skill_source,
            app_version=args.app_version,
            overlay_registry_path=args.overlay_registry.resolve() if args.overlay_registry else None,
        )
    except (OSError, ValueError, json.JSONDecodeError, tomllib.TOMLDecodeError) as exc:
        print(json.dumps({"schema": SCHEMA, "ok": False, "fatal_error": str(exc)}, indent=2), file=sys.stderr)
        return 2
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(text, encoding="utf-8")
    print(text)
    return 1 if args.fail_on_high and not payload["ok"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
