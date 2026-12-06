from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from skill_arbiter.plugin_manifest import (
    DEFAULT_INVENTORY_PROJECTION,
    DescriptorSpec,
    FRONTDOOR_TOOLS,
    PluginManifestError,
    build_plugin_manifest,
    catalog_describe,
    catalog_invoke,
    catalog_list,
    frontdoor_call,
    project_descriptors,
    read_quarantine_state,
    validate_loopback_endpoint,
    validate_plugin_manifest,
)


class SkillArbiterPluginManifestTests(unittest.TestCase):
    def test_default_manifest_is_full_grouped_read_only_projection(self) -> None:
        manifest = build_plugin_manifest()

        validation = validate_plugin_manifest(manifest)

        self.assertTrue(validation["ok"], validation["errors"])
        self.assertEqual(manifest["groups"], ["media", "repo-app", "arbiter", "web"])
        self.assertEqual(
            [row["name"] for row in manifest["frontdoors"]],
            list(FRONTDOOR_TOOLS),
        )
        self.assertTrue(manifest["read_only"])
        self.assertTrue(manifest["quarantine_aware"])
        self.assertEqual(manifest["quarantine_override"], "ALWAYS_BLOCK")
        self.assertTrue(manifest["always_block_codes"])
        self.assertFalse(manifest["source_scope"]["external_connectivity_claimed"])
        self.assertEqual(manifest["inventory_projection"], DEFAULT_INVENTORY_PROJECTION)
        self.assertEqual(
            {row["group"] for row in manifest["descriptors"]},
            {"media", "repo-app", "arbiter", "web"},
        )

    def test_file_source_hash_is_bound_and_drift_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.md"
            source.write_text("source-v1\n", encoding="utf-8")
            descriptor = DescriptorSpec(
                descriptor_id="arbiter.test",
                display_name="Test Arbiter Source",
                group="arbiter",
                description="Read-only test source metadata.",
                source_ref="repo://test/source.md",
                source_path=str(source),
            )
            self.assertNotIn("source_path", descriptor.to_dict())
            self.assertIn("source_path", descriptor.to_dict(include_local_path=True))
            manifest = build_plugin_manifest(
                descriptors=[descriptor],
                source_resolver=lambda spec: Path(spec.source_path),
            )
            row = manifest["descriptors"][0]
            expected = hashlib.sha256(source.read_bytes()).hexdigest()
            self.assertEqual(row["source_sha256"], expected)
            self.assertEqual(row["source_hash_basis"], "file")
            self.assertTrue(row["source_available"])
            self.assertNotIn("source_path", row)
            self.assertIn("source_hash_recompute_required:arbiter.test", validate_plugin_manifest(manifest)["errors"])
            self.assertTrue(
                validate_plugin_manifest(
                    manifest,
                    source_resolver=lambda spec: source if spec.source_ref == "repo://test/source.md" else None,
                )["ok"]
            )

            source.write_text("source-v2\n", encoding="utf-8")
            bound_row = descriptor.to_dict(include_local_path=True)
            bound_row["source_sha256"] = expected
            bound_row["source_hash_basis"] = "file"
            with self.assertRaises(PluginManifestError):
                project_descriptors(
                    [bound_row],
                    source_resolver=lambda spec: Path(spec.source_path),
                )

    def test_quarantine_blocks_invoke_but_keeps_descriptor_visible(self) -> None:
        descriptor = DescriptorSpec(
            descriptor_id="media.test",
            display_name="Test Media Source",
            group="media",
            description="Read-only test media metadata.",
            source_ref="repo://test/media.md",
            quarantine_key="test-media",
        )
        manifest = build_plugin_manifest(
            descriptors=[descriptor],
            quarantine_state={"quarantined_skills": ["test-media"], "blocked_paths": []},
        )

        hidden = catalog_list(manifest)
        visible = catalog_list(manifest, include_quarantined=True)
        blocked = catalog_invoke(manifest, "media.test", "read_source_metadata")

        self.assertEqual(hidden["descriptors"], [])
        self.assertEqual(len(visible["descriptors"]), 1)
        self.assertEqual(visible["descriptors"][0]["quarantine_state"], "quarantined")
        self.assertTrue(visible["descriptors"][0]["always_block"])
        self.assertEqual(blocked["status"], "blocked")
        self.assertEqual(blocked["reason"], "descriptor_quarantined")
        self.assertEqual(blocked["execution"], "not_started")

        blocked_by_path = build_plugin_manifest(
            descriptors=[descriptor],
            quarantine_state={"quarantined_skills": [], "blocked_paths": ["repo://test/media.md"]},
        )
        self.assertEqual(blocked_by_path["descriptors"][0]["quarantine_state"], "quarantined")

    def test_redacted_local_source_path_still_drives_quarantine(self) -> None:
        descriptor = DescriptorSpec(
            descriptor_id="media.private-path",
            display_name="Private local source",
            group="media",
            description="Read-only local source metadata.",
            source_ref="repo://logical/not-blocked.md",
            source_path="C:\\Private\\blocked-source.md",
        )
        rows = project_descriptors(
            [descriptor],
            quarantine_state={
                "quarantined_skills": [],
                "blocked_paths": ["C:\\Private\\blocked-source.md"],
            },
            include_local_paths=False,
        )
        self.assertNotIn("source_path", rows[0])
        self.assertEqual(rows[0]["quarantine_state"], "quarantined")
        self.assertTrue(rows[0]["always_block"])

    def test_catalog_describe_and_invoke_are_read_only_and_do_not_echo_arguments(self) -> None:
        manifest = build_plugin_manifest(
            descriptors=[
                {
                    "descriptor_id": "web.test",
                    "display_name": "Test Web Source",
                    "group": "web",
                    "description": "Read-only test web metadata.",
                    "source_ref": "web://example.test",
                }
            ]
        )

        described = catalog_describe(manifest, "web.test")
        invoked = catalog_invoke(
            manifest,
            "web.test",
            "read_inventory",
            {"private_value": "must-not-be-echoed"},
        )

        self.assertEqual(described["frontdoor"], FRONTDOOR_TOOLS[1])
        self.assertEqual(invoked["frontdoor"], FRONTDOOR_TOOLS[2])
        self.assertEqual(invoked["status"], "accepted")
        self.assertEqual(invoked["execution"], "not_started")
        self.assertNotIn("private_value", json.dumps(invoked))
        self.assertNotIn("must-not-be-echoed", json.dumps(invoked))

        listed = frontdoor_call(manifest, "starframe.mcp.catalog.list", {"group": "web"})
        self.assertEqual(listed["frontdoor"], FRONTDOOR_TOOLS[0])

    def test_write_marker_and_manifest_tampering_fail_closed(self) -> None:
        with self.assertRaises(PluginManifestError):
            build_plugin_manifest(
                descriptors=[
                    {
                        "descriptor_id": "repo-app.bad",
                        "display_name": "Bad source",
                        "group": "repo-app",
                        "description": "Read-only descriptor that can write files.",
                        "source_ref": "repo://bad",
                    }
                ]
            )

        manifest = build_plugin_manifest()
        manifest["descriptors"][0]["description"] = "tampered"
        validation = validate_plugin_manifest(manifest)
        self.assertFalse(validation["ok"])
        self.assertIn("descriptor_catalog_hash_drift", validation["errors"])

    def test_read_quarantine_state_is_read_only_and_missing_safe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = read_quarantine_state(Path(tmp) / "missing.json")
            state_path = Path(tmp) / "state.json"
            state_path.write_text(
                json.dumps({"quarantined_skills": ["z", "a"], "blocked_paths": ["blocked"]}),
                encoding="utf-8",
            )
            state = read_quarantine_state(state_path)

        self.assertFalse(missing["state_present"])
        self.assertTrue(missing["state_valid"])
        self.assertEqual(state["quarantined_skills"], ["a", "z"])
        self.assertEqual(state["blocked_paths"], ["blocked"])

    def test_malformed_quarantine_state_fails_closed_for_every_descriptor(self) -> None:
        descriptor = DescriptorSpec(
            descriptor_id="arbiter.invalid-state",
            display_name="Invalid state source",
            group="arbiter",
            description="Read-only invalid-state metadata.",
            source_ref="repo://test/invalid-state.md",
        )
        manifest = build_plugin_manifest(
            descriptors=[descriptor],
            quarantine_state={"quarantined_skills": "not-a-list"},
        )

        row = manifest["descriptors"][0]
        blocked = catalog_invoke(manifest, "arbiter.invalid-state", "describe")

        self.assertEqual(row["quarantine_state"], "invalid")
        self.assertFalse(row["invoke_allowed"])
        self.assertTrue(row["always_block"])
        self.assertEqual(blocked["reason"], "quarantine_state_invalid")

        with tempfile.TemporaryDirectory() as tmp:
            state_path = Path(tmp) / "broken.json"
            state_path.write_text("{broken", encoding="utf-8")
            state = read_quarantine_state(state_path)
        self.assertFalse(state["state_valid"])
        self.assertEqual(state["state_error"], "state_unreadable")
        invalid_manifest = build_plugin_manifest(
            descriptors=[descriptor],
            quarantine_state=state,
        )
        self.assertEqual(invalid_manifest["descriptors"][0]["quarantine_state"], "invalid")

    def test_catalog_pagination_reports_hidden_quarantine_totals(self) -> None:
        descriptors = [
            DescriptorSpec(
                descriptor_id=f"web.page-{index}",
                display_name=f"Page {index}",
                group="web",
                description="Read-only pagination metadata.",
                source_ref=f"web://example.test/{index}",
                quarantine_key=f"page-{index}",
            )
            for index in range(3)
        ]
        manifest = build_plugin_manifest(
            descriptors=descriptors,
            quarantine_state={"quarantined_skills": ["page-1"], "blocked_paths": []},
        )

        page = catalog_list(manifest, page=1, page_size=1)
        all_rows = catalog_list(manifest, include_quarantined=True, page=2, page_size=2)

        self.assertEqual(page["total"], 3)
        self.assertEqual(page["visible_total"], 2)
        self.assertEqual(page["quarantined_total"], 1)
        self.assertTrue(page["has_more"])
        self.assertEqual(len(page["quarantined_descriptors"]), 1)
        self.assertEqual(all_rows["total"], 3)
        self.assertEqual(len(all_rows["descriptors"]), 1)

    def test_unsafe_sources_metadata_and_arguments_fail_closed(self) -> None:
        for source_ref in ("https://evil.example", "javascript://evil", "repo://../escape"):
            with self.subTest(source_ref=source_ref), self.assertRaises(PluginManifestError):
                build_plugin_manifest(
                    descriptors=[
                        {
                            "descriptor_id": "web.unsafe",
                            "display_name": "Unsafe source",
                            "group": "web",
                            "description": "Read-only unsafe source metadata.",
                            "source_ref": source_ref,
                        }
                    ]
                )

        with self.assertRaises(PluginManifestError):
            build_plugin_manifest(
                descriptors=[
                    DescriptorSpec(
                        descriptor_id="repo-app.unsafe-path",
                        display_name="Unsafe path",
                        group="repo-app",
                        description="Read-only unsafe path metadata.",
                        source_ref="repo://test/path.md",
                        source_path="..\\secret.txt",
                    )
                ]
            )

        manifest = build_plugin_manifest()
        blocked = catalog_invoke(
            manifest,
            "web.openai-docs",
            "read_inventory",
            {f"key-{index}": "x" for index in range(25)},
        )
        self.assertEqual(blocked["status"], "blocked")
        self.assertEqual(blocked["reason"], "arguments_key_limit_exceeded")

    def test_endpoint_and_frontdoor_hash_tamper_is_detected(self) -> None:
        manifest = build_plugin_manifest()
        manifest["endpoint_policy"]["network_access"] = True
        validation = validate_plugin_manifest(manifest)
        self.assertFalse(validation["ok"])
        self.assertIn("endpoint_policy_invalid", validation["errors"])

        manifest = build_plugin_manifest()
        manifest["frontdoors"][0]["source_sha256"] = "0" * 64
        validation = validate_plugin_manifest(manifest)
        self.assertFalse(validation["ok"])
        self.assertIn("frontdoor_source_hash_drift:skill_arbiter.catalog.list", validation["errors"])

    def test_metadata_is_bounded_and_loopback_endpoint_policy_is_fail_closed(self) -> None:
        manifest = build_plugin_manifest(
            descriptors=[
                {
                    "descriptor_id": "arbiter.metadata",
                    "display_name": "Bounded metadata",
                    "group": "arbiter",
                    "description": "Read-only bounded metadata.",
                    "source_ref": "repo://test/metadata.md",
                    "metadata": {
                        "api_token": "do-not-leak",
                        "path": "C:\\Users\\<USER>\\private.txt",
                        "nested": {"text": "x" * 5000},
                    },
                }
            ]
        )
        metadata = manifest["descriptors"][0]["metadata"]
        self.assertEqual(metadata["api_token"], "[REDACTED]")
        self.assertEqual(metadata["path"], "[REDACTED_PATH]")
        self.assertLessEqual(len(json.dumps(metadata)), 8192)

        self.assertEqual(validate_loopback_endpoint("http://127.0.0.1:8890/mcp"), "http://127.0.0.1:8890/mcp")
        for endpoint in (
            "https://example.com/mcp",
            "http://127.0.0.1/mcp?token=secret",
            "http://user:pass@127.0.0.1/mcp",
        ):
            with self.subTest(endpoint=endpoint), self.assertRaises(PluginManifestError):
                validate_loopback_endpoint(endpoint)


if __name__ == "__main__":
    unittest.main()
