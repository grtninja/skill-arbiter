from __future__ import annotations

from skill_arbiter.plugin_compatibility import (
    classify_plugin_row,
    classify_plugin_skill_row,
    reconcile,
)


def test_known_vendor_plugin_extension_is_compatibility_record() -> None:
    row = classify_plugin_row(
        {
            "plugin": "sites",
            "marketplace": "openai-bundled",
            "enabled": True,
            "root": None,
            "passed": False,
            "errors": ["plugin.json field `openaiCapabilities` is not accepted by plugin validation"],
        }
    )

    assert row["compatibility_class"] == "vendor_schema_extension_loaded_by_current_app"
    assert row["admission"] == "admitted_with_compatibility_record"


def test_known_vendor_skill_extension_is_compatibility_record() -> None:
    row = classify_plugin_skill_row(
        {
            "exposed_name": "expo:use-dom",
            "marketplace": "openai-curated-remote",
            "plugin_enabled": True,
            "root": None,
            "passed": False,
            "message": "Unexpected key(s) in SKILL.md frontmatter: version. Allowed properties are: name",
        }
    )

    assert row["compatibility_class"] == "vendor_skill_schema_extension_loaded_by_current_app"
    assert row["admission"] == "admitted_with_compatibility_record"


def test_unknown_enabled_failure_remains_blocking() -> None:
    payload = reconcile(
        {
            "plugins": [
                {
                    "plugin": "unknown",
                    "marketplace": "openai-curated-remote",
                    "enabled": True,
                    "root": None,
                    "passed": False,
                    "errors": ["unexpected executable outside declared root"],
                }
            ],
            "plugin_skills": [],
        }
    )

    assert payload["ok"] is False
    assert payload["summary"]["plugin_blocking_enabled"] == 1


def test_disabled_configured_plugin_without_cache_is_not_a_live_blocker() -> None:
    row = classify_plugin_row(
        {
            "plugin": "unused",
            "marketplace": "openai-curated-remote",
            "enabled": False,
            "root": None,
            "passed": False,
            "errors": ["no current manifest path"],
        }
    )

    assert row["compatibility_class"] == "disabled_configured_plugin_not_cached"
    assert row["admission"] == "not_installed_disabled"
