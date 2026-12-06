import json
import tempfile
import unittest
from pathlib import Path

from skill_arbiter.skill_census import (
    import_skill_census_receipt,
    skill_census_analytics,
    validate_skill_census_receipt,
)


class SkillCensusReceiptTests(unittest.TestCase):
    def _receipt(self) -> dict:
        return {
            "schema": "starframe.skill-census.receipt.v1",
            "receipt_id": "soundwave-20260901",
            "machine": "SOUNDWAVE3",
            "coverage": {
                "started_at": "2026-08-23T04:00:00Z",
                "ended_at": "2026-09-01T11:11:07Z",
            },
            "scan": {
                "jsonl_files": 10,
                "unique_sessions": 10,
                "parse_errors": 0,
                "duplicate_command_identities": 0,
                "non_root_sessions_with_skill_reads": 7,
            },
            "outside_current_root": {
                "skill_md_commands": {"total": 8, "success": 7, "failed": 1},
                "raw_canonical_groups": {"total": 6, "success": 5, "failed": 1},
                "raw_successful_installed_path_references": 4,
                "raw_unique_labels": 2,
                "raw_per_skill_counts": {"github": 3, "legacy-label": 1},
                "strict_currently_resolvable_groups": {"total": 4, "success": 3, "failed": 1},
                "strict_successful_references": 3,
                "strict_unique_skill_names": 2,
                "strict_per_skill_counts": {"github": 2, "white-hat": 1},
                "unresolved_historical_labels": ["legacy-label"],
            },
            "current_root": {
                "skill_md_commands": {"total": 2, "success": 2, "failed": 0},
                "raw_canonical_groups": {"total": 1, "success": 1, "failed": 0},
                "raw_successful_installed_path_references": 2,
                "raw_unique_labels": 1,
                "raw_per_skill_counts": {"github": 2},
            },
            "first_class_skill_invocation_events": {
                "status": "not_available_in_scanned_history",
                "observed_count": None,
            },
            "explicit_named_owner_activation_requests": 1,
        }

    def test_valid_receipt_preserves_strict_raw_and_current_root_counts_separately(self):
        receipt = self._receipt()
        result = validate_skill_census_receipt(receipt)
        self.assertTrue(result["ok"])
        self.assertEqual(result["status"], "canonical")
        self.assertEqual(result["strict_successful_references"], 3)
        self.assertEqual(result["outside_raw_successful_references"], 4)
        self.assertEqual(result["current_root_raw_successful_references"], 2)
        self.assertIsNone(result["first_class_skill_invocations_exact"])
        self.assertEqual(
            result["first_class_skill_invocation_evidence_status"],
            "not_available_in_scanned_history",
        )

    def test_frequency_checksum_mismatch_is_preserved_but_not_admitted_as_canonical(self):
        receipt = self._receipt()
        receipt["outside_current_root"]["strict_successful_references"] = 4
        receipt["outside_current_root"]["strict_unique_skill_names"] = 3
        result = validate_skill_census_receipt(receipt)
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "reconciliation_required")
        self.assertIn("strict_frequency_sum_mismatch", result["errors"])
        self.assertIn("strict_frequency_name_count_mismatch", result["errors"])

        with tempfile.TemporaryDirectory() as directory:
            ledger = Path(directory) / "skill-census-events.jsonl"
            event = import_skill_census_receipt(ledger, receipt)
            self.assertEqual(event["status"], "reconciliation_required")
            analytics = skill_census_analytics(ledger)
            self.assertEqual(analytics["canonical_receipts"], 0)
            self.assertEqual(analytics["reconciliation_required_receipts"], 1)
            self.assertEqual(analytics["strict_successful_references"], 0)

    def test_canonical_import_is_idempotent_and_does_not_double_count_current_root(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = Path(directory) / "skill-census-events.jsonl"
            receipt = self._receipt()
            first = import_skill_census_receipt(ledger, receipt)
            second = import_skill_census_receipt(ledger, receipt)
            self.assertEqual(first["receipt_sha256"], second["receipt_sha256"])
            analytics = skill_census_analytics(ledger)
            self.assertEqual(analytics["canonical_receipts"], 1)
            self.assertEqual(analytics["strict_successful_references"], 3)
            self.assertEqual(analytics["outside_raw_successful_references"], 4)
            self.assertEqual(analytics["current_root_raw_successful_references"], 2)
            self.assertEqual(analytics["combined_raw_successful_references"], 6)
            self.assertEqual(analytics["skill_md_commands_total"], 10)
            self.assertEqual(analytics["skill_md_commands_success"], 9)
            self.assertEqual(analytics["skill_md_commands_failed"], 1)
            self.assertEqual(analytics["unique_sessions_scanned"], 10)
            self.assertEqual(analytics["parse_errors"], 0)
            self.assertEqual(analytics["duplicate_command_identities"], 0)
            self.assertEqual(analytics["strict_per_skill_counts"]["github"], 2)
            self.assertEqual(analytics["current_root_raw_per_skill_counts"]["github"], 2)
            self.assertIsNone(analytics["first_class_skill_invocations_exact"])

    def test_regenerated_receipt_id_does_not_duplicate_covered_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = Path(directory) / "skill-census-events.jsonl"
            first_receipt = self._receipt()
            regenerated_receipt = self._receipt()
            regenerated_receipt["receipt_id"] = "soundwave-20260901-regenerated"

            first = import_skill_census_receipt(ledger, first_receipt)
            regenerated = import_skill_census_receipt(ledger, regenerated_receipt)

            self.assertEqual(regenerated["event_id"], first["event_id"])
            self.assertEqual(
                regenerated["evidence_sha256"], first["evidence_sha256"]
            )
            analytics = skill_census_analytics(ledger)
            self.assertEqual(analytics["receipts_total"], 1)
            self.assertEqual(analytics["canonical_receipts_seen"], 1)
            self.assertEqual(analytics["canonical_receipts"], 1)
            self.assertEqual(analytics["strict_successful_references"], 3)
            self.assertEqual(analytics["duplicate_evidence_receipts_ignored"], 0)
            self.assertFalse(analytics["analytics_reconciliation_required"])

    def test_analytics_deduplicates_preexisting_regenerated_receipt_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = Path(directory) / "skill-census-events.jsonl"
            first = import_skill_census_receipt(ledger, self._receipt())
            regenerated = dict(first)
            regenerated["event_id"] = "legacy-regenerated-event"
            regenerated["receipt_id"] = "soundwave-20260901-regenerated"
            regenerated["receipt_sha256"] = "f" * 64
            regenerated.pop("evidence_sha256", None)
            with ledger.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps(regenerated, sort_keys=True) + "\n")

            analytics = skill_census_analytics(ledger)

            self.assertEqual(analytics["receipts_total"], 2)
            self.assertEqual(analytics["canonical_receipts_seen"], 2)
            self.assertEqual(analytics["canonical_receipts"], 1)
            self.assertEqual(analytics["strict_successful_references"], 3)
            self.assertEqual(analytics["duplicate_evidence_receipts_ignored"], 1)
            self.assertEqual(analytics["overlapping_coverage_receipts_ignored"], 0)
            self.assertFalse(analytics["analytics_reconciliation_required"])

    def test_analytics_excludes_partially_overlapping_coverage_for_same_machine(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = Path(directory) / "skill-census-events.jsonl"
            first_receipt = self._receipt()
            overlapping_receipt = self._receipt()
            overlapping_receipt["receipt_id"] = "soundwave-20260905-overlap"
            overlapping_receipt["coverage"] = {
                "started_at": "2026-08-31T00:00:00Z",
                "ended_at": "2026-09-05T00:00:00Z",
            }

            first = import_skill_census_receipt(ledger, first_receipt)
            overlapping = import_skill_census_receipt(ledger, overlapping_receipt)
            analytics = skill_census_analytics(ledger)

            self.assertNotEqual(overlapping["event_id"], first["event_id"])
            self.assertEqual(analytics["receipts_total"], 2)
            self.assertEqual(analytics["canonical_receipts_seen"], 2)
            self.assertEqual(analytics["canonical_receipts"], 1)
            self.assertEqual(analytics["strict_successful_references"], 3)
            self.assertEqual(analytics["duplicate_evidence_receipts_ignored"], 0)
            self.assertEqual(analytics["overlapping_coverage_receipts_ignored"], 1)
            self.assertTrue(analytics["analytics_reconciliation_required"])
            self.assertEqual(
                analytics["coverage_conflicts"],
                [
                    {
                        "machine": "SOUNDWAVE3",
                        "kept_receipt_id": first["receipt_id"],
                        "kept_receipt_sha256": first["receipt_sha256"],
                        "ignored_receipt_id": overlapping["receipt_id"],
                        "ignored_receipt_sha256": overlapping["receipt_sha256"],
                        "reason": "overlapping_coverage",
                    }
                ],
            )

    def test_analytics_sums_adjacent_and_cross_machine_coverage(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = Path(directory) / "skill-census-events.jsonl"
            import_skill_census_receipt(ledger, self._receipt())

            adjacent = self._receipt()
            adjacent["receipt_id"] = "soundwave-20260902"
            adjacent["coverage"] = {
                "started_at": "2026-09-01T11:11:07Z",
                "ended_at": "2026-09-02T11:11:07Z",
            }
            import_skill_census_receipt(ledger, adjacent)

            other_machine = self._receipt()
            other_machine["receipt_id"] = "other-machine-20260901"
            other_machine["machine"] = "OTHER-MACHINE"
            import_skill_census_receipt(ledger, other_machine)

            analytics = skill_census_analytics(ledger)

            self.assertEqual(analytics["canonical_receipts_seen"], 3)
            self.assertEqual(analytics["canonical_receipts"], 3)
            self.assertEqual(analytics["strict_successful_references"], 9)
            self.assertEqual(analytics["duplicate_evidence_receipts_ignored"], 0)
            self.assertEqual(analytics["overlapping_coverage_receipts_ignored"], 0)
            self.assertFalse(analytics["analytics_reconciliation_required"])
            self.assertEqual(analytics["coverage_conflicts"], [])

    def test_private_paths_or_raw_commands_are_not_permitted_in_receipt(self):
        receipt = self._receipt()
        receipt["raw_command"] = "Get-Content <PRIVATE_SKILL_PATH>"
        result = validate_skill_census_receipt(receipt)
        self.assertFalse(result["ok"])
        self.assertIn("unsupported_top_level_field:raw_command", result["errors"])
        self.assertNotIn("<PRIVATE_SKILL_PATH>", json.dumps(result))


if __name__ == "__main__":
    unittest.main()
