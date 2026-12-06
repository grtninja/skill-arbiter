from __future__ import annotations

import unittest

from skill_arbiter.outcome_semantics import build_outcome_semantics


class OutcomeSemanticsTests(unittest.TestCase):
    def test_success_records_submitted_delivery(self) -> None:
        result = build_outcome_semantics(
            "success",
            scope="quest",
            final_outcome="Delivered the guarded local change.",
            deliverables=["patched route"],
            evidence=["current-head review"],
        )

        self.assertEqual(result["delivery_state"], "succeeded")
        self.assertEqual(result["submit_state"], "submitted")
        self.assertTrue(result["delivery_succeeded"])
        self.assertTrue(result["terminal"])
        self.assertFalse(result["needs_follow_up"])
        self.assertEqual(result["deliverable_count"], 1)
        self.assertEqual(result["evidence_count"], 1)

    def test_blocked_and_failed_are_terminal_follow_up_states(self) -> None:
        for outcome in ["blocked", "failed"]:
            with self.subTest(outcome=outcome):
                result = build_outcome_semantics(outcome, scope="collaboration")
                self.assertFalse(result["delivery_succeeded"])
                self.assertTrue(result["terminal"])
                self.assertTrue(result["needs_follow_up"])
                self.assertEqual(result["delivery_state"], outcome)
                self.assertEqual(result["submit_state"], outcome)

    def test_partial_is_explicit_non_success_delivery(self) -> None:
        result = build_outcome_semantics("partial", scope="quest", deliverables=["one lane merged"])

        self.assertEqual(result["delivery_state"], "partial")
        self.assertEqual(result["submit_state"], "partial")
        self.assertFalse(result["delivery_succeeded"])
        self.assertTrue(result["needs_follow_up"])
        self.assertTrue(result["has_deliverables"])


if __name__ == "__main__":
    unittest.main()
