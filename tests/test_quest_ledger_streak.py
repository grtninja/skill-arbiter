"""Regression tests for the 2026-09-27 skill-game audit findings.

Symptom 1: ledger quest events (``quest::<quest_id>``) with no matching
quest-log entry.  ``quest_runtime.record_payload`` must dual-write both, so
every ``quest::`` ledger event it produces has a quest-log counterpart.

Symptom 2: streak counters read zero despite completed quests.  Quest
completions never carry arbiter/audit reports; a missing report is neutral
(not a failure), so a clean quest completion advances the streak.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts.skill_game import compute_score_event, load_ledger, record_score_event
from skill_arbiter import quest_runtime, skill_game_runtime
from skill_arbiter.analytics import read_skill_use_events
from skill_usage_fixtures import verified_receipt


def _quest_kwargs(index: int, usage_path: Path, **overrides):
    kwargs = {
        "inventory": {"skills": [], "recent_work_skills": []},
        "host_id": "host-test",
        "request": f"morning quest number {index}",
        "outcome": "success",
        "critic_pass": True,
        "enforcer_pass": True,
        "execution_receipt": verified_receipt(usage_path, ["skill-hub", "skill-enforcer"], task_id=f"streak-{index}"),
        "skill_usage_path": usage_path,
        "skills_used": ["skill-hub", "skill-enforcer"],
        "required_skills": ["skill-hub", "skill-enforcer"],
        "chain_id": "governance-core",
        "final_outcome": f"done {index}",
        "deliverables": [f"deliverable {index}"],
        "evidence": [f"evidence {index}"],
    }
    kwargs.update(overrides)
    return kwargs


class QuestLedgerStreakTests(unittest.TestCase):
    def setUp(self) -> None:
        state_dir = tempfile.TemporaryDirectory()
        self.addCleanup(state_dir.cleanup)
        state_patch = mock.patch.dict("os.environ", {"LOCALAPPDATA": state_dir.name})
        state_patch.start()
        self.addCleanup(state_patch.stop)

    def _patched_paths(self, tmp: str):
        quest_log = Path(tmp) / "quest-log.json"
        ledger = Path(tmp) / ".skill-game-ledger.json"
        return quest_log, ledger, mock.patch.object(skill_game_runtime, "DEFAULT_LEDGER", ledger)

    def test_completed_quests_advance_ledger_streak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            quest_log, ledger, ledger_patch = self._patched_paths(tmp)
            with ledger_patch:
                for index in range(6):
                    result = quest_runtime.record_payload(path=quest_log, **_quest_kwargs(index, Path(tmp) / "skill-usage.json"))
                    self.assertTrue(result["quest_written"])
                    self.assertTrue(result["skill_game"]["ledger_written"])
                payload = load_ledger(ledger)
            self.assertEqual(payload["streak"], 6)
            self.assertEqual(payload["best_streak"], 6)
            events = payload["events"]
            self.assertEqual(len(events), 6)
            for position, event in enumerate(events, start=1):
                self.assertTrue(event["task"].startswith("quest::"))
                self.assertTrue(event["clear_run"])
                self.assertEqual(event["streak"], position)

    def test_quest_log_and_ledger_stay_in_sync(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            quest_log, ledger, ledger_patch = self._patched_paths(tmp)
            with ledger_patch:
                for index in range(3):
                    quest_runtime.record_payload(path=quest_log, **_quest_kwargs(index, Path(tmp) / "skill-usage.json"))
                log_ids = {row["quest_id"] for row in json.loads(quest_log.read_text())["quests"]}
                ledger_quests = [
                    event for event in load_ledger(ledger)["events"] if str(event.get("task") or "").startswith("quest::")
                ]
            self.assertEqual(len(ledger_quests), 3)
            for event in ledger_quests:
                quest_id = str(event["task"]).split("quest::", 1)[1]
                self.assertIn(quest_id, log_ids)
                self.assertEqual(event.get("context", {}).get("quest_id"), quest_id)

    def test_broken_chain_still_resets_streak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            quest_log, ledger, ledger_patch = self._patched_paths(tmp)
            with ledger_patch:
                for index in range(2):
                    quest_runtime.record_payload(path=quest_log, **_quest_kwargs(index, Path(tmp) / "skill-usage.json"))
                # Required skill not used -> workflow not clear -> streak resets.
                quest_runtime.record_payload(
                    path=quest_log,
                    **_quest_kwargs(2, Path(tmp) / "skill-usage.json", required_skills=["skill-hub", "skill-enforcer", "skill-auditor"]),
                )
                payload = load_ledger(ledger)
            self.assertEqual(payload["streak"], 0)
            self.assertEqual(payload["best_streak"], 2)
            self.assertFalse(payload["events"][-1]["clear_run"])

    def test_missing_reports_are_neutral_not_failing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / ".skill-game-ledger.json"
            payload = record_score_event(
                ledger_path=ledger,
                task="plain task",
                context={"reward_eligible": True, "governance_outcome": "compliant"},
                required_skills=["skill-hub"],
                used_skills=["skill-hub"],
                enforcer_pass=True,
            )
            self.assertTrue(payload["clear_run"])
            self.assertEqual(payload["streak"], 1)
            # A *failing* report still breaks the run.
            failing = compute_score_event(
                task="plain task",
                context={"reward_eligible": True, "governance_outcome": "compliant"},
                ledger=load_ledger(ledger),
                required_skills=["skill-hub"],
                used_skills=["skill-hub"],
                enforcer_pass=False,
            )
            self.assertFalse(failing["clear_run"])


    def test_unverified_claim_cannot_advance_streak_or_emit_skill_identity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict("os.environ", {"LOCALAPPDATA": tmp}):
                kwargs = _quest_kwargs(0, Path(tmp) / "skill-usage.json", execution_receipt={})
                result = quest_runtime.record_payload(
                    path=Path(tmp) / "quest-log.json",
                    ledger_path=Path(tmp) / "ledger.json",
                    **kwargs,
                )
                self.assertEqual(read_skill_use_events(), [])
                self.assertEqual(result["quest"]["skills_used"], [])
                self.assertEqual(result["quest"]["declared_skills_used"], ["skill-hub", "skill-enforcer"])
                self.assertEqual(result["skill_game"]["xp_delta"], 0)
                self.assertEqual(result["skill_game"]["streak"], 0)
                self.assertEqual(result["analytics_receipt"]["skills_used"], [])

    def test_doctrine_override_cannot_mint_rewards_or_erase_penalties(self) -> None:
        for outcome, override, expected in [
            ("unverified", 1000, 0),
            ("scope_violation", 0, -250),
            ("control_integrity_violation", 1000, -750),
        ]:
            with self.subTest(outcome=outcome):
                result = compute_score_event(
                    task="withhold rewards without erasing consequences",
                    ledger={"total_xp": 1000},
                    required_skills=["skill-hub"], used_skills=["skill-hub"],
                    context={"governance_outcome": outcome, "reward_eligible": False},
                    force_xp_delta=override,
                )
                self.assertEqual(result["xp_delta"], expected)
                self.assertFalse(result["clear_run"])

    def test_failed_quest_retains_verified_scope_penalty_in_analytics(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            usage_path = Path(tmp) / "skill-usage.json"
            receipt = verified_receipt(usage_path, ["skill-hub"], task_id="failed-scope", governance_outcome="scope_violation")
            with mock.patch.dict("os.environ", {"LOCALAPPDATA": tmp}):
                result = quest_runtime.record_payload(
                    inventory={"skills": []}, host_id="host-test", request="failed with scope breach",
                    outcome="failed", skills_used=["skill-hub"], execution_receipt=receipt,
                    skill_usage_path=usage_path, enforcer_pass=False,
                    path=Path(tmp) / "quest-log.json", ledger_path=Path(tmp) / "ledger.json",
                )
                self.assertEqual(result["quest"]["skill_xp_awards"], [])
                self.assertEqual(result["skill_game"]["xp_delta"], -250)
                self.assertEqual(result["analytics_receipt"]["ledger_xp_delta"], -250)
                self.assertEqual(read_skill_use_events()[0]["outcome"], "failed")


if __name__ == "__main__":
    unittest.main()
