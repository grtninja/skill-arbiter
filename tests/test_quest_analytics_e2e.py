"""End-to-end proof: the skill game works for real.

Proves the doctrine against the runtime using the work-derived
``skill-admission-pipeline`` quest chain (PR #60, 10 checkpoints walking the
master loop):

1. POSITIVE: drive the chain to ``complete``, run the critic, confirm XP is
   awarded per the bonus rules, confirm the ledger and quest log agree, and
   confirm an analytics receipt was emitted.
2. NEGATIVE: drive the chain to fail-closed, confirm it awards NO XP anywhere
   (quest awards, ledger delta) while still recording the event for forensics.
3. CRITIC GATE: success without an acceptable critic pass is rejected.
4. RECEIPTS: malformed receipts are rejected; agent attribution flows through.

All state is hermetic (temp quest log, temp ledger, temp LOCALAPPDATA for the
audit log). Nothing touches the operator's real ledger.
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from skill_arbiter.analytics import (
    build_receipt,
    build_skill_use,
    emit_skill_use,
    read_skill_use_events,
    skill_usage_summary,
    validate_receipt_payload,
)
from skill_arbiter.audit_log import read_audit_events
from skill_arbiter.contracts import AnalyticsReceipt, SKILL_USE_EVENT_SCHEMA, SkillUseEvent
from skill_arbiter.paths import analytics_ledger_path
from skill_arbiter.quest_runtime import record_payload, status_payload
from skill_usage_fixtures import verified_receipt


# Mirrors plugins/quest-chains/skill-admission-pipeline/1.0.0/chain.json (PR #60):
# 10 checkpoints walking receive -> plan -> set_goal -> entry_skill -> chain ->
# fail_closed_or_complete -> recheck -> repeat.
ADMISSION_CHECKPOINTS = [
    {"checkpoint_id": "receive-candidate", "label": "Receive candidate", "status": "done",
     "evidence": ["candidate intake record: proof-skill-e2e, synthetic test skill"]},
    {"checkpoint_id": "plan-admission-lanes", "label": "Plan admission lanes", "status": "done",
     "evidence": ["lane plan: validate, policy review, promote, ledger"]},
    {"checkpoint_id": "set-admission-goal", "label": "Set admission goal", "status": "done",
     "evidence": ["goal record: proof-skill-e2e clears the promotion bar"]},
    {"checkpoint_id": "enter-via-skill-hub", "label": "Enter via skill-hub", "status": "done",
     "evidence": ["entry verdict: candidate not yet admitted"]},
    {"checkpoint_id": "validate-candidate", "label": "Validate candidate", "status": "done",
     "evidence": ["validator output: frontmatter ok, schema ok, hygiene ok"]},
    {"checkpoint_id": "policy-gate-review", "label": "Policy gate review", "status": "done",
     "evidence": ["skill-enforcer verdict: within governance boundaries"]},
    {"checkpoint_id": "promote-and-ledger", "label": "Promote and ledger", "status": "done",
     "evidence": ["admission evidence bundle recorded"]},
    {"checkpoint_id": "fail-closed-or-complete", "label": "Fail closed or complete", "status": "done",
     "evidence": ["signed promotion completion"]},
    {"checkpoint_id": "recheck-ledger-truth", "label": "Recheck ledger truth", "status": "done",
     "evidence": ["critic verdict: acceptable pass, all checks satisfied"]},
    {"checkpoint_id": "repeat-loop", "label": "Repeat loop", "status": "done",
     "evidence": ["repeat-readiness handoff recorded"]},
]

ADMISSION_SKILLS = [
    "skill-hub",
    "multitask-orchestrator",
    "request-loopback-resume",
    "skill-common-sense-engineering",
    "skill-auditor",
    "skill-enforcer",
    "skill-trust-ledger",
    "skill-arbiter-lockdown-admission",
]

BASE_KWARGS = dict(
    inventory={"skills": [], "recent_work_skills": []},
    host_id="e2e-proof-host",
    request="admit synthetic proof skill proof-skill-e2e through the private-first SOP",
    chain_id="skill-admission-pipeline",
    title="E2E proof: skill admission pipeline",
    repo_scope=["skill-arbiter-private"],
    agent_id="muse-e2e-proof",
)


class QuestE2EProofTests(unittest.TestCase):
    def _hermetic(self, tmp: str):
        log_path = Path(tmp) / "quest-log.json"
        ledger_path = Path(tmp) / "ledger.json"
        env = mock.patch.dict(os.environ, {"LOCALAPPDATA": tmp})
        return log_path, ledger_path, env

    def test_positive_path_full_plugin_progression_plus_critic_pass_earns_xp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path, ledger_path, env = self._hermetic(tmp)
            with env:
                result = record_payload(
                    **BASE_KWARGS,
                    outcome="success",
                    critic_pass=True,
                    skills_used=list(ADMISSION_SKILLS),
                    enforcer_pass=True,
                    execution_receipt=verified_receipt(Path(tmp) / "skill-usage.json", list(ADMISSION_SKILLS), task_id="positive_path_full_plugin_progression_plus_critic_pass_earns_xp", actor="e2e-proof-host"),
                    skill_usage_path=Path(tmp) / "skill-usage.json",
                    required_skills=list(ADMISSION_SKILLS),
                    checkpoints=[dict(item) for item in ADMISSION_CHECKPOINTS],
                    steps=[
                        {"step_id": f"step-{index}", "label": f"Run {name}",
                         "status": "done", "skills": [name]}
                        for index, name in enumerate(ADMISSION_SKILLS, start=1)
                    ],
                    final_outcome="proof-skill-e2e admitted: validated, policy-gated, ledgered.",
                    deliverables=["admission evidence bundle", "ledger entry"],
                    evidence=["validator output", "enforcer verdict", "critic pass record"],
                    path=log_path,
                    ledger_path=ledger_path,
                )

            quest = result["quest"]
            awards = quest["skill_xp_awards"]

            # --- quest XP per the bonus rules ---
            # base 35 + 10/checkpoint (10) + 5/step (8) = 175 per skill;
            # +10 primary anchor on skill-hub; +60 new-skill discovery each.
            self.assertEqual(len(awards), len(ADMISSION_SKILLS))
            by_skill = {item["skill"]: item for item in awards}
            self.assertEqual(by_skill["skill-hub"]["xp"], 175 + 10 + 60)
            self.assertIn("primary_chain_anchor", by_skill["skill-hub"]["bonus_modifiers"])
            for name in ADMISSION_SKILLS[1:]:
                self.assertEqual(by_skill[name]["xp"], 175 + 60)
                self.assertIn("new_skill_discovery", by_skill[name]["bonus_modifiers"])

            # --- critic + agent attribution recorded ---
            self.assertTrue(quest["critic_pass"])
            self.assertEqual(quest["agent_id"], "muse-e2e-proof")

            # --- ledger agrees: bonus recorded, delta positive ---
            skill_game = result["skill_game"]
            self.assertGreater(int(skill_game["xp_delta"]), 0)
            categories = [item["category"] for item in skill_game["breakdown"]]
            self.assertIn("bonus", categories)

            # --- ledger + quest log consistency: same quest_id in both ---
            log_quests = json.loads(log_path.read_text(encoding="utf-8"))["quests"]
            self.assertEqual(len(log_quests), 1)
            self.assertEqual(log_quests[0]["quest_id"], quest["quest_id"])
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
            ledger_contexts = [event.get("context", {}) for event in ledger["events"]]
            self.assertTrue(
                any(ctx.get("quest_id") == quest["quest_id"] for ctx in ledger_contexts),
                "ledger event must reference the same quest_id as the quest log",
            )

            # --- analytics receipt emitted and consistent ---
            receipt = result["analytics_receipt"]
            self.assertEqual(receipt["schema"], "starframe.analytics_receipt.v1")
            self.assertEqual(receipt["agent_id"], "muse-e2e-proof")
            self.assertEqual(receipt["quest_id"], quest["quest_id"])
            self.assertEqual(receipt["outcome"], "success")
            self.assertTrue(receipt["critic_pass"])
            self.assertEqual(receipt["checkpoints_done"], 10)
            self.assertEqual(receipt["checkpoints_total"], 10)
            self.assertEqual(receipt["xp_awarded"], sum(item["xp"] for item in awards))
            self.assertEqual(receipt["ledger_xp_delta"], int(skill_game["xp_delta"]))

            # --- receipt reached the audit surface the UI consumes ---
            with env:
                events = read_audit_events()
            receipt_events = [event for event in events if event.get("event_type") == "analytics_receipt"]
            self.assertTrue(
                any(event.get("subject") == quest["quest_id"] for event in receipt_events),
                "analytics receipt must be visible on the audit surface",
            )

            # --- status payload (what the UI polls) shows the quest ---
            status = status_payload(BASE_KWARGS["inventory"], path=log_path)
            self.assertEqual(status["quest_count"], 1)
            self.assertEqual(status["completed_count"], 1)

    def test_negative_path_fail_closed_awards_no_xp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path, ledger_path, env = self._hermetic(tmp)
            failed_checkpoints = []
            for item in ADMISSION_CHECKPOINTS:
                row = dict(item)
                if row["checkpoint_id"] == "validate-candidate":
                    row["status"] = "failed"
                    row["evidence"] = ["validator output: schema violation, candidate quarantined"]
                elif row["checkpoint_id"] in {"policy-gate-review", "promote-and-ledger",
                                              "fail-closed-or-complete", "recheck-ledger-truth", "repeat-loop"}:
                    row["status"] = "pending"
                    row["evidence"] = []
                failed_checkpoints.append(row)
            with env:
                result = record_payload(
                    **BASE_KWARGS,
                    outcome="failed",
                    skills_used=list(ADMISSION_SKILLS),
                    enforcer_pass=True,
                    execution_receipt=verified_receipt(Path(tmp) / "skill-usage.json", list(ADMISSION_SKILLS), task_id="negative_path_fail_closed_awards_no_xp", actor="e2e-proof-host"),
                    skill_usage_path=Path(tmp) / "skill-usage.json",
                    required_skills=list(ADMISSION_SKILLS),
                    checkpoints=failed_checkpoints,
                    final_outcome="",
                    deliverables=[],
                    evidence=["quarantine record"],
                    path=log_path,
                    ledger_path=ledger_path,
                )

            quest = result["quest"]

            # --- NO XP anywhere on fail-closed ---
            self.assertEqual(quest["skill_xp_awards"], [])
            self.assertEqual(int(result["skill_game"]["xp_delta"]), 0)
            categories = [item["category"] for item in result["skill_game"]["breakdown"]]
            self.assertIn("doctrine_gate", categories)

            # --- the event is still recorded for forensics (retry, not vanish) ---
            log_quests = json.loads(log_path.read_text(encoding="utf-8"))["quests"]
            self.assertEqual(log_quests[0]["outcome"], "failed")
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
            self.assertEqual(len(ledger["events"]), 1)
            self.assertEqual(ledger["events"][0]["used_skills"], list(ADMISSION_SKILLS))

            # --- receipt says failed with zero XP ---
            receipt = result["analytics_receipt"]
            self.assertEqual(receipt["outcome"], "failed")
            self.assertEqual(receipt["xp_awarded"], 0)
            self.assertEqual(receipt["ledger_xp_delta"], 0)

    def test_critic_gate_rejects_success_without_acceptable_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path, ledger_path, env = self._hermetic(tmp)
            kwargs = dict(
                **BASE_KWARGS,
                outcome="success",
                skills_used=["skill-hub"],
                final_outcome="done",
                deliverables=["proof"],
                evidence=["proof"],
                path=log_path,
                ledger_path=ledger_path,
            )
            with env:
                with self.assertRaises(ValueError):
                    record_payload(**kwargs, critic_pass=False)
                with self.assertRaises(ValueError):
                    record_payload(**kwargs)  # critic_pass=None also fails closed

    def test_cloud_agent_receipt_validates_and_attributes(self) -> None:
        # Simulates the PR-thread relay: Codex cloud emits a receipt; the
        # local relay validates it before ingestion.
        receipt = build_receipt(
            agent_id="codex-cloud",
            quest_id="skill-admission-pipeline:abc123",
            chain_id="skill-admission-pipeline",
            outcome="success",
            critic_pass=True,
            skills_used=["skill-hub", "skill-auditor"],
            checkpoints_done=10,
            checkpoints_total=10,
            xp_awarded=490,
            ledger_xp_delta=1000,
        )
        validated = validate_receipt_payload(receipt.to_dict())
        self.assertIsInstance(validated, AnalyticsReceipt)
        self.assertEqual(validated.agent_id, "codex-cloud")

        with tempfile.TemporaryDirectory() as tmp:
            log_path, ledger_path, env = self._hermetic(tmp)
            kwargs = {key: value for key, value in BASE_KWARGS.items() if key != "agent_id"}
            with env:
                result = record_payload(
                    **kwargs,
                    agent_id="codex-cloud",
                    outcome="success",
                    critic_pass=True,
                    skills_used=["skill-hub", "skill-auditor"],
                    enforcer_pass=True,
                    execution_receipt=verified_receipt(Path(tmp) / "skill-usage.json", ["skill-hub", "skill-auditor"], task_id="cloud_agent_receipt_validates_and_attributes", actor="e2e-proof-host"),
                    skill_usage_path=Path(tmp) / "skill-usage.json",
                    required_skills=["skill-hub", "skill-auditor"],
                    checkpoints=[dict(item) for item in ADMISSION_CHECKPOINTS],
                    final_outcome="Codex-completed admission, relayed via PR thread.",
                    deliverables=["admission evidence bundle"],
                    evidence=["validator output", "critic pass record"],
                    path=log_path,
                    ledger_path=ledger_path,
                )
            self.assertEqual(result["quest"]["agent_id"], "codex-cloud")
            self.assertEqual(result["analytics_receipt"]["agent_id"], "codex-cloud")

    def test_malformed_receipts_rejected(self) -> None:
        with self.assertRaises(ValueError):
            validate_receipt_payload({"schema": "wrong.schema", "agent_id": "x", "quest_id": "y"})
        with self.assertRaises(ValueError):
            validate_receipt_payload({"schema": "starframe.analytics_receipt.v1", "quest_id": "y"})
        with self.assertRaises(ValueError):
            validate_receipt_payload({
                "schema": "starframe.analytics_receipt.v1",
                "agent_id": "x", "quest_id": "y", "outcome": "maybe",
            })
        with self.assertRaises(ValueError):
            build_receipt(agent_id="", quest_id="y", outcome="success")


if __name__ == "__main__":
    unittest.main()


class SharedTaxonomyLedgerTests(unittest.TestCase):
    """The fix for zero consistency: one event taxonomy, one shared ledger.

    Eddie's screenshots (2026-09-27): Codex cloud reported "Skills used: 0"
    while OpenClaw local reported 315 with real skill names, and Codex's 71
    plugin calls were all labeled "Computer Use" — four surfaces, four
    taxonomies, no shared ledger. These tests prove every skill execution
    emits one identity-preserving event (name, chain, quest, outcome, XP)
    into the single ledger every surface reads.
    """

    def _hermetic(self, tmp: str):
        env = mock.patch.dict(os.environ, {"LOCALAPPDATA": tmp})
        return env

    def test_quest_recording_emits_one_identity_event_per_skill(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self._hermetic(tmp):
                result = record_payload(
                    **BASE_KWARGS,
                    outcome="success",
                    critic_pass=True,
                    skills_used=list(ADMISSION_SKILLS),
                    enforcer_pass=True,
                    execution_receipt=verified_receipt(Path(tmp) / "skill-usage.json", list(ADMISSION_SKILLS), task_id="quest_recording_emits_one_identity_event_per_skill", actor="e2e-proof-host"),
                    skill_usage_path=Path(tmp) / "skill-usage.json",
                    required_skills=list(ADMISSION_SKILLS),
                    checkpoints=[dict(item) for item in ADMISSION_CHECKPOINTS],
                    plugin_id="quest-chains/skill-admission-pipeline/1.0.0",
                    final_outcome="admitted",
                    deliverables=["bundle"],
                    evidence=["critic pass"],
                    path=Path(tmp) / "quest-log.json",
                    ledger_path=Path(tmp) / "ledger.json",
                )
                events = read_skill_use_events()
                self.assertEqual(len(events), len(ADMISSION_SKILLS))
                awards = {
                    item["skill"]: item["xp"]
                    for item in result["quest"]["skill_xp_awards"]
                }
                names = {event["skill_name"] for event in events}
                self.assertEqual(names, set(ADMISSION_SKILLS))
                for event in events:
                    self.assertEqual(event["outcome"], "completed")
                    self.assertEqual(event["xp_awarded"], awards[event["skill_name"]])
                    self.assertEqual(event["quest_id"], result["quest"]["quest_id"])
                    self.assertEqual(event["chain_id"], "skill-admission-pipeline")
                    self.assertEqual(event["agent_id"], "muse-e2e-proof")
                    self.assertEqual(
                        event["plugin_id"], "quest-chains/skill-admission-pipeline/1.0.0"
                    )
                    # Identity is never collapsed into a generic label.
                    self.assertNotEqual(event["skill_name"], "Computer Use")

    def test_fail_closed_quest_skills_record_failed_with_zero_xp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self._hermetic(tmp):
                record_payload(
                    **BASE_KWARGS,
                    outcome="failed",
                    skills_used=["skill-hub", "skill-auditor"],
                    enforcer_pass=True,
                    execution_receipt=verified_receipt(Path(tmp) / "skill-usage.json", ["skill-hub", "skill-auditor"], task_id="fail_closed_quest_skills_record_failed_with_zero_xp", actor="e2e-proof-host"),
                    skill_usage_path=Path(tmp) / "skill-usage.json",
                    required_skills=["skill-hub", "skill-auditor"],
                    checkpoints=[dict(item) for item in ADMISSION_CHECKPOINTS],
                    final_outcome="fail-closed: candidate rejected",
                    deliverables=["rejection evidence"],
                    evidence=["validator failure"],
                    path=Path(tmp) / "quest-log.json",
                    ledger_path=Path(tmp) / "ledger.json",
                )
                events = read_skill_use_events()
                self.assertEqual(len(events), 2)
                for event in events:
                    self.assertEqual(event["outcome"], "failed")
                    self.assertEqual(event["xp_awarded"], 0)

    def test_summary_is_the_one_aggregation_every_surface_reads(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self._hermetic(tmp):
                # Local agent run.
                emit_skill_use(
                    build_skill_use(
                        agent_id="muse-local",
                        skill_name="$skill-installer",
                        outcome="completed",
                        host_id="soundwave",
                        xp_awarded=245,
                    )
                )
                emit_skill_use(
                    build_skill_use(
                        agent_id="muse-local",
                        skill_name="$skill-hub",
                        outcome="completed",
                        host_id="soundwave",
                        plugin_id="quest-chains/skill-admission-pipeline/1.0.0",
                        chain_id="skill-admission-pipeline",
                        xp_awarded=175,
                    )
                )
                # Cloud agent run arriving through a relay: validated, then
                # written to the SAME ledger with its own agent_id.
                cloud = SkillUseEvent.from_dict(
                    build_skill_use(
                        agent_id="codex-cloud",
                        skill_name="$skill-hub",
                        outcome="failed",
                        host_id="codex-cloud-vm",
                        chain_id="skill-admission-pipeline",
                    ).to_dict()
                )
                emit_skill_use(cloud)
                summary = skill_usage_summary()
                self.assertEqual(summary["schema"], "starframe.skill_usage_summary.v1")
                self.assertEqual(summary["total_runs"], 3)
                self.assertEqual(summary["skill_count"], 2)
                installer = next(
                    item for item in summary["skills"]
                    if item["skill_name"] == "$skill-installer"
                )
                self.assertEqual(installer["runs"], 1)
                self.assertEqual(installer["completed"], 1)
                self.assertEqual(installer["total_xp"], 245)
                hub = next(
                    item for item in summary["skills"]
                    if item["skill_name"] == "$skill-hub"
                )
                self.assertEqual(hub["runs"], 2)
                self.assertEqual(hub["completed"], 1)
                self.assertEqual(hub["failed"], 1)
                self.assertEqual(hub["total_xp"], 175)
                self.assertEqual(
                    hub["plugin_ids"], ["quest-chains/skill-admission-pipeline/1.0.0"]
                )
                self.assertEqual(summary["by_agent"]["muse-local"], 2)
                self.assertEqual(summary["by_agent"]["codex-cloud"], 1)
                self.assertEqual(
                    summary["by_plugin"]["quest-chains/skill-admission-pipeline/1.0.0"], 1
                )
                self.assertTrue(summary["coverage_from"])

    def test_skill_use_validation_rejects_bad_events(self) -> None:
        with self.assertRaises(ValueError):
            build_skill_use(agent_id="", skill_name="$skill-hub", outcome="completed")
        with self.assertRaises(ValueError):
            build_skill_use(agent_id="x", skill_name="", outcome="completed")
        with self.assertRaises(ValueError):
            build_skill_use(agent_id="x", skill_name="$skill-hub", outcome="maybe")
        with self.assertRaises(ValueError):
            SkillUseEvent.from_dict({"schema": "wrong.schema", "agent_id": "x", "skill_name": "y", "outcome": "completed"})
        with self.assertRaises(ValueError):
            SkillUseEvent.from_dict({
                "schema": SKILL_USE_EVENT_SCHEMA, "agent_id": "x",
                "skill_name": "y", "outcome": "exploded",
            })

    def test_skill_usage_endpoint_serves_summary(self) -> None:
        from http import HTTPStatus
        from types import SimpleNamespace

        from skill_arbiter.agent_routes import handle_get

        module = SimpleNamespace(
            skill_usage_summary=lambda: {
                "schema": "starframe.skill_usage_summary.v1",
                "total_runs": 3,
                "skills": [{"skill_name": "$skill-hub", "runs": 3}],
            }
        )
        state = SimpleNamespace(host_id="host-test")
        status, payload = handle_get(module, state, "/v1/analytics/skill-usage")
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(payload["host_id"], "host-test")
        self.assertEqual(payload["total_runs"], 3)
        self.assertEqual(payload["skills"][0]["skill_name"], "$skill-hub")

    def test_replayed_relay_handoff_counts_one_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self._hermetic(tmp):
                event = build_skill_use(
                    agent_id="muse-local",
                    skill_name="$skill-hub",
                    outcome="completed",
                    host_id="soundwave",
                    xp_awarded=245,
                )
                # Same event object re-emitted: the cloud-to-local relay retry.
                emit_skill_use(event)
                emit_skill_use(event)
                summary = skill_usage_summary()
                self.assertEqual(summary["event_count"], 1)
                self.assertEqual(summary["total_runs"], 1)
                self.assertEqual(len(summary["skills"]), 1)
                self.assertEqual(summary["skills"][0]["runs"], 1)
                self.assertEqual(summary["skills"][0]["total_xp"], 245)
                # Identical rebuilds produce the same content-addressed id.
                again = build_skill_use(
                    agent_id="muse-local",
                    skill_name="$skill-hub",
                    outcome="completed",
                    host_id="soundwave",
                    xp_awarded=245,
                )
                self.assertEqual(again.event_id, event.event_id)
