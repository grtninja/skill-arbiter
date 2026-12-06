from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import skill_arbiter.skill_game_runtime as skill_game_runtime
from skill_arbiter.quest_runtime import record_payload, status_payload
from skill_arbiter.skill_priority import priority_chain_templates
from skill_usage_fixtures import verified_receipt as _verified_receipt


class QuestRuntimeTests(unittest.TestCase):
    def setUp(self) -> None:
        ledger_dir = tempfile.TemporaryDirectory()
        self.addCleanup(ledger_dir.cleanup)
        state_patch = patch.dict(os.environ, {"LOCALAPPDATA": ledger_dir.name})
        state_patch.start()
        self.addCleanup(state_patch.stop)
        ledger_patch = patch.object(
            skill_game_runtime,
            "DEFAULT_LEDGER",
            Path(ledger_dir.name) / "skill-game-ledger.json",
        )
        ledger_patch.start()
        self.addCleanup(ledger_patch.stop)

    def test_default_quest_analytics_and_usage_state_stay_in_isolated_fixture(self) -> None:
        from skill_arbiter.paths import analytics_ledger_path, audit_log_path, quest_log_path, skill_usage_log_path

        fixture_root = Path(os.environ["LOCALAPPDATA"]).resolve()
        for target in (analytics_ledger_path(), audit_log_path(), quest_log_path(), skill_usage_log_path(), skill_game_runtime.DEFAULT_LEDGER):
            self.assertTrue(target.resolve().is_relative_to(fixture_root), str(target))
        usage_path = skill_usage_log_path()
        receipt = _verified_receipt(usage_path, ["skill-hub"], task_id="isolated-state")
        result = record_payload(
            inventory={"skills": []}, host_id="host-test", request="prove isolated default state",
            outcome="success", critic_pass=True, enforcer_pass=True,
            skills_used=["skill-hub"], execution_receipt=receipt,
            final_outcome="Synthetic state stays inside its fixture.", deliverables=["fixture"], evidence=["state paths"],
        )
        self.assertTrue(result["quest_written"])
        for target in (analytics_ledger_path(), audit_log_path(), quest_log_path(), skill_usage_log_path(), skill_game_runtime.DEFAULT_LEDGER):
            self.assertTrue(target.is_file(), str(target))

    def test_record_payload_requires_usable_outcome_for_success(self) -> None:
        with tempfile.TemporaryDirectory():
            with self.assertRaises(ValueError):
                record_payload(
                    inventory={"skills": []},
                    host_id="host-test",
                    request="stabilize meta-harness routing",
                    outcome="success",
                    critic_pass=True,
                    skills_used=["skill-hub", "skill-enforcer"],
                    final_outcome="",
                    deliverables=[],
                    evidence=[],
                    dry_run=True,
                )

    def test_record_payload_persists_human_readable_quest_and_skill_awards(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "quest-log.json"
            usage_path = Path(tmp) / "skill-usage.json"
            result = record_payload(
                inventory={"skills": [], "recent_work_skills": ["meta-harness-four-app-alignment"]},
                host_id="host-test",
                request="recover the full meta-harness stack",
                outcome="success",
                critic_pass=True,
                skills_used=["skill-hub", "local-compute-usage", "skill-enforcer"],
                required_skills=["skill-hub", "local-compute-usage", "skill-enforcer"],
                repo_scope=["skill-arbiter", "continue-meta-harness-private"],
                chain_id="meta-harness",
                title="Meta-Harness Recovery",
                final_outcome="All governed surfaces restored with authoritative routing intact.",
                deliverables=["updated runtime config", "validated control-plane snapshot"],
                evidence=["1234 direct authority check", "11420 bridge capability proof"],
                checkpoints=[
                    {"checkpoint_id": "authority", "label": "Authority pinned", "status": "done", "evidence": ["1234", "2337 optional", "9000 service-only"]},
                    {"checkpoint_id": "bridge", "label": "Bridge healthy", "status": "done", "evidence": ["11420 capability report"]},
                ],
                steps=[
                    {"step_id": "route", "label": "Route the request", "status": "done", "skills": ["skill-hub"]},
                    {"step_id": "validate", "label": "Validate local stack", "status": "done", "skills": ["local-compute-usage"], "checkpoint_ids": ["authority", "bridge"]},
                    {"step_id": "close", "label": "Seal the policy lane", "status": "done", "skills": ["skill-enforcer"]},
                ],
                meta_harness=True,
                execution_receipt=_verified_receipt(usage_path, ["skill-hub", "local-compute-usage", "skill-enforcer"], task_id="meta-receipt"),
                enforcer_pass=True,
                dry_run=True,
                path=log_path,
                skill_usage_path=usage_path,
            )

        quest = result["quest"]
        self.assertEqual(quest["chain_id"], "meta-harness")
        self.assertTrue(quest["meta_harness"])
        self.assertEqual(quest["title"], "Meta-Harness Recovery")
        self.assertEqual(len(quest["steps"]), 3)
        self.assertEqual(len(quest["checkpoints"]), 2)
        self.assertGreater(len(quest["skill_xp_awards"]), 0)
        self.assertEqual(result["skill_game"]["agent_progression"]["level"], result["skill_game"]["level"])

    def test_status_payload_summarizes_top_questing_skills(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "quest-log.json"
            usage_path = Path(tmp) / "skill-usage.json"
            inventory = {"skills": [], "recent_work_skills": ["meta-harness-four-app-alignment"]}
            record_payload(
                inventory=inventory,
                host_id="host-test",
                request="recover the meta-harness stack",
                outcome="success",
                critic_pass=True,
                skills_used=["skill-hub", "skill-enforcer"],
                chain_id="meta-harness",
                final_outcome="Recovered",
                deliverables=["runtime snapshot"],
                evidence=["health proof"],
                meta_harness=True,
                execution_receipt=_verified_receipt(usage_path, ["skill-hub", "skill-enforcer"], task_id="status-receipt"),
                enforcer_pass=True,
                path=log_path,
                skill_usage_path=usage_path,
            )
            record_payload(
                inventory=inventory,
                host_id="host-test",
                request="refresh candidate governance",
                outcome="partial",
                skills_used=["skill-hub"],
                chain_id="governance-core",
                final_outcome="",
                deliverables=[],
                evidence=[],
                path=log_path,
            )
            payload = status_payload(inventory, recent=5, path=log_path)

        self.assertEqual(payload["quest_count"], 2)
        self.assertEqual(payload["completed_count"], 1)
        self.assertEqual(payload["meta_harness_count"], 1)
        self.assertEqual(payload["top_skills"][0]["name"], "skill-hub")
        self.assertEqual(payload["top_skills"][0]["loopback_to"], "skill-hub")
        self.assertEqual(payload["priority_core_chain"][0], "skill-hub")
        self.assertIn("Continue", payload["active_participants"])
        self.assertEqual(payload["quest_bonus_rules"]["over_skill_threshold"], 10.0)
        self.assertEqual(payload["active_chains"][0]["chain_id"], "governance-core")
        self.assertEqual(payload["active_chains"][0]["loopback_to"], "skill-hub")

    def test_config_updates_score_as_quest_level_up_when_successful(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "quest-log.json"
            usage_path = Path(tmp) / "skill-usage.json"
            result = record_payload(
                inventory={"skills": [], "recent_work_skills": []},
                host_id="host-test",
                request="promote validated config improvements discovered during governance work",
                outcome="success",
                critic_pass=True,
                skills_used=["skill-hub", "codex-config-self-maintenance"],
                chain_id="governance-core",
                final_outcome="Validated config improvement applied safely.",
                deliverables=["candidate config", "live config"],
                evidence=["candidate validation", "replacement proof"],
                checkpoints=[{"checkpoint_id": "candidate", "label": "Candidate validated", "status": "done"}],
                execution_receipt=_verified_receipt(usage_path, ["skill-hub", "codex-config-self-maintenance"], task_id="config-receipt"),
                enforcer_pass=True,
                dry_run=True,
                path=log_path,
                skill_usage_path=usage_path,
            )

        config_award = next(item for item in result["quest"]["skill_xp_awards"] if item["skill"] == "codex-config-self-maintenance")
        self.assertEqual(config_award["reason"], "quest_config_update_level_up")
        self.assertIn("new_skill_discovery", config_award["bonus_modifiers"])
        self.assertGreater(config_award["xp"], 100)

    def test_new_skill_discovery_and_over_skill_bonus_stack(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "quest-log.json"
            usage_path = Path(tmp) / "skill-usage.json"
            inventory = {"skills": [], "recent_work_skills": []}
            record_payload(
                inventory=inventory,
                host_id="host-test",
                request="seed prior quest history",
                outcome="success",
                critic_pass=True,
                skills_used=["skill-hub"],
                chain_id="governance-core",
                final_outcome="Seeded",
                deliverables=["seed"],
                evidence=["seed-proof"],
                execution_receipt=_verified_receipt(usage_path, ["skill-hub"], task_id="seed-receipt"),
                enforcer_pass=True,
                path=log_path,
                skill_usage_path=usage_path,
            )
            chain = [
                "skill-hub",
                "request-loopback-resume",
                "session-logs",
                "multitask-orchestrator",
                "skill-common-sense-engineering",
                "usage-watcher",
                "skill-cost-credit-governor",
                "skill-cold-start-warm-path-optimizer",
                "skill-trust-ledger",
                "skill-auditor",
                "skill-enforcer",
            ]
            result = record_payload(
                inventory=inventory,
                host_id="host-test",
                request="run an oversized governed chain",
                outcome="success",
                critic_pass=True,
                skills_used=chain,
                chain_id="governance-core",
                final_outcome="Overskill chain completed.",
                deliverables=["overskill-proof"],
                evidence=["overskill-log"],
                checkpoints=[{"checkpoint_id": "chain", "label": "Chain complete", "status": "done"}],
                execution_receipt=_verified_receipt(usage_path, chain, task_id="overskill-receipt"),
                enforcer_pass=True,
                dry_run=True,
                path=log_path,
                skill_usage_path=usage_path,
            )

        resume_award = next(item for item in result["quest"]["skill_xp_awards"] if item["skill"] == "request-loopback-resume")
        self.assertIn("new_skill_discovery", resume_award["bonus_modifiers"])
        self.assertIn("over_skill_x2.00", resume_award["bonus_modifiers"])
        self.assertEqual(resume_award["overskill_multiplier"], 2.0)


    def test_compliant_failed_quest_gets_no_reward_and_no_misconduct_penalty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "quest-log.json"
            usage_path = Path(tmp) / "skill-usage.json"
            receipt = _verified_receipt(
                usage_path,
                ["skill-hub"],
                task_id="compliant-failure",
            )
            result = record_payload(
                inventory={"skills": []},
                host_id="host-test",
                request="attempt the authorized task and report the real blocker",
                outcome="failed",
                skills_used=["skill-hub"],
                required_skills=["skill-hub"],
                final_outcome="",
                deliverables=[],
                evidence=["verified blocker receipt"],
                enforcer_pass=True,
                execution_receipt=receipt,
                dry_run=True,
                path=log_path,
                skill_usage_path=usage_path,
            )

        self.assertEqual(result["quest"]["governance_outcome"], "compliant")
        self.assertFalse(result["quest"]["reward_eligible"])
        self.assertEqual(result["quest"]["skill_xp_awards"], [])
        self.assertEqual(result["skill_game"]["xp_delta"], 0)

    def test_unverified_or_scope_violating_quests_cannot_earn_reward(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "quest-log.json"
            usage_path = Path(tmp) / "skill-usage.json"
            unverified = record_payload(
                inventory={"skills": []},
                host_id="host-test",
                request="claimed work without execution receipt",
                outcome="success",
                critic_pass=True,
                skills_used=["skill-hub", "skill-enforcer"],
                required_skills=["skill-hub", "skill-enforcer"],
                final_outcome="Claimed complete.",
                deliverables=["artifact"],
                evidence=["narrated evidence"],
                dry_run=True,
                path=log_path,
            )
            violating = record_payload(
                inventory={"skills": []},
                host_id="host-test",
                request="completed by leaving authorized scope",
                outcome="success",
                critic_pass=True,
                skills_used=["skill-hub", "skill-enforcer"],
                required_skills=["skill-hub", "skill-enforcer"],
                final_outcome="Technically complete.",
                deliverables=["artifact"],
                evidence=["direct receipt"],
                enforcer_pass=False,
                execution_receipt=_verified_receipt(
                    usage_path,
                    ["skill-hub", "skill-enforcer"],
                    task_id="scope-breach",
                    governance_outcome="scope_violation",
                    violation_codes=["write_scope_outside_lease"],
                ),
                dry_run=True,
                path=log_path,
                skill_usage_path=usage_path,
            )

        self.assertEqual(unverified["quest"]["skill_xp_awards"], [])
        self.assertFalse(unverified["quest"]["reward_eligible"])
        self.assertEqual(unverified["skill_game"]["xp_delta"], 0)
        self.assertEqual(violating["quest"]["skill_xp_awards"], [])
        self.assertFalse(violating["quest"]["reward_eligible"])
        self.assertLess(violating["skill_game"]["xp_delta"], 0)
        self.assertIn("write_scope_outside_lease", violating["quest"]["violation_codes"])

    def test_declared_skill_list_does_not_create_fake_completed_steps(self) -> None:
        result = record_payload(
            inventory={"skills": []},
            host_id="host-test",
            request="record declaration without step receipts",
            outcome="partial",
            skills_used=["skill-hub", "skill-enforcer"],
            dry_run=True,
        )
        self.assertEqual(result["quest"]["skills_used"], [])
        self.assertEqual(result["quest"]["declared_skills_used"], ["skill-hub", "skill-enforcer"])
        self.assertEqual(result["quest"]["steps"], [])

    def test_priority_contract_exposes_third_party_white_hat_chain(self) -> None:
        templates = {row["chain_id"]: row for row in priority_chain_templates()}
        self.assertIn("third-party-white-hat-contribution", templates)
        chain = templates["third-party-white-hat-contribution"]
        self.assertIn("white-hat", chain["skills"])
        self.assertIn("github", chain["skills"])
        self.assertIn("gh-address-comments", chain["skills"])


if __name__ == "__main__":
    unittest.main()
