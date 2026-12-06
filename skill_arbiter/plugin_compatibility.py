"""Classify live vendor plugin schema extensions against local validators."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Iterable


VENDOR_MARKETPLACES = {
    "openai-bundled",
    "openai-curated",
    "openai-curated-remote",
    "openai-primary-runtime",
}

KNOWN_PLUGIN_EXTENSION_ERRORS = (
    re.compile(r"plugin\.json field `(?:bundledContentVariant|openaiCapabilities|hooks)` is not accepted"),
    re.compile(r"plugin\.json field `interface\.(?:brandColorDark|supportURL)` is not accepted"),
    re.compile(r"`\.app\.json` app `[^`]+` field `(?:capabilities|required|optional)` is not accepted"),
    re.compile(r"skill `[^`]+` agent field `interface\.icon_(?:small|large) must stay inside the plugin archive"),
    re.compile(r"skill `[^`]+` agent field `policy\.products` is not accepted"),
)

KNOWN_SKILL_EXTENSION_ERRORS = (
    re.compile(
        r"Unexpected key\(s\) in SKILL\.md frontmatter: "
        r"(?:version|references|compatibility|disable-model-invocation)\."
    ),
    re.compile(r"Name '(?:Presentations|Spreadsheets)' should be hyphen-case"),
)


def _sha256(path: Path) -> str:
    if not path.is_file():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _all_known(errors: Iterable[str], patterns: tuple[re.Pattern[str], ...]) -> bool:
    values = [str(value) for value in errors]
    return bool(values) and all(any(pattern.search(value) for pattern in patterns) for value in values)


def _is_vendor_row(row: dict[str, Any]) -> bool:
    return str(row.get("marketplace") or "") in VENDOR_MARKETPLACES


def classify_plugin_row(row: dict[str, Any]) -> dict[str, Any]:
    result = dict(row)
    root = Path(str(row["root"])) if row.get("root") else None
    result["manifest_sha256"] = _sha256(root / ".codex-plugin" / "plugin.json") if root else ""
    if row.get("passed"):
        result.update(
            compatibility_class="official_validator_pass",
            severity="info",
            admission="admitted_if_enabled",
        )
    elif not row.get("enabled") and not row.get("root"):
        result.update(
            compatibility_class="disabled_configured_plugin_not_cached",
            severity="info",
            admission="not_installed_disabled",
        )
    elif _is_vendor_row(row) and _all_known(row.get("errors") or [], KNOWN_PLUGIN_EXTENSION_ERRORS):
        enabled = bool(row.get("enabled"))
        result.update(
            compatibility_class="vendor_schema_extension_loaded_by_current_app",
            severity="medium" if enabled else "low",
            admission="admitted_with_compatibility_record" if enabled else "cached_not_active",
        )
    else:
        enabled = bool(row.get("enabled"))
        result.update(
            compatibility_class="blocking_validator_failure",
            severity="high" if enabled else "medium",
            admission="block" if enabled else "quarantine_cached_candidate",
        )
    return result


def classify_plugin_skill_row(row: dict[str, Any]) -> dict[str, Any]:
    result = dict(row)
    root = Path(str(row["root"])) if row.get("root") else None
    result["skill_sha256"] = _sha256(root / "SKILL.md") if root else ""
    if row.get("passed"):
        result.update(
            compatibility_class="official_validator_pass",
            severity="info",
            admission="admitted_if_plugin_enabled",
        )
    elif _is_vendor_row(row) and _all_known([str(row.get("message") or "")], KNOWN_SKILL_EXTENSION_ERRORS):
        enabled = bool(row.get("plugin_enabled"))
        result.update(
            compatibility_class="vendor_skill_schema_extension_loaded_by_current_app",
            severity="medium" if enabled else "low",
            admission="admitted_with_compatibility_record" if enabled else "cached_not_active",
        )
    else:
        enabled = bool(row.get("plugin_enabled"))
        result.update(
            compatibility_class="blocking_validator_failure",
            severity="high" if enabled else "medium",
            admission="block" if enabled else "quarantine_cached_candidate",
        )
    return result


def reconcile(payload: dict[str, Any]) -> dict[str, Any]:
    plugins = [classify_plugin_row(row) for row in payload.get("plugins") or []]
    skills = [classify_plugin_skill_row(row) for row in payload.get("plugin_skills") or []]
    blocking_enabled_plugins = [
        row for row in plugins if row["admission"] == "block" and row.get("enabled")
    ]
    blocking_enabled_skills = [
        row
        for row in skills
        if row["admission"] == "block" and row.get("plugin_enabled")
    ]
    return {
        "schema": "starframe.plugin_validator_compatibility.v1",
        "source_schema": payload.get("schema"),
        "summary": {
            "plugin_rows": len(plugins),
            "plugin_official_pass": sum(row["passed"] for row in plugins),
            "plugin_vendor_extensions": sum(
                row["compatibility_class"] == "vendor_schema_extension_loaded_by_current_app"
                for row in plugins
            ),
            "plugin_blocking_enabled": len(blocking_enabled_plugins),
            "plugin_blocking_cached": sum(
                row["compatibility_class"] == "blocking_validator_failure"
                and not row.get("enabled")
                for row in plugins
            ),
            "plugin_disabled_not_cached": sum(
                row["compatibility_class"] == "disabled_configured_plugin_not_cached"
                for row in plugins
            ),
            "plugin_skill_rows": len(skills),
            "plugin_skill_official_pass": sum(row["passed"] for row in skills),
            "plugin_skill_vendor_extensions": sum(
                row["compatibility_class"]
                == "vendor_skill_schema_extension_loaded_by_current_app"
                for row in skills
            ),
            "plugin_skill_blocking_enabled": len(blocking_enabled_skills),
            "plugin_skill_blocking_cached": sum(
                row["compatibility_class"] == "blocking_validator_failure"
                and not row.get("plugin_enabled")
                for row in skills
            ),
        },
        "plugins": plugins,
        "plugin_skills": skills,
        "blocking_enabled_plugins": blocking_enabled_plugins,
        "blocking_enabled_plugin_skills": blocking_enabled_skills,
        "ok": not blocking_enabled_plugins and not blocking_enabled_skills,
    }
