import tempfile
import unittest
from pathlib import Path

from skill_arbiter.skill_router import (
    append_routing_event,
    append_usage_event,
    discover_skills,
    load_routing_events,
    route_prompt,
    routing_analytics,
    routing_context,
)


SKILL_TEMPLATE = """---
name: {name}
description: {description}
---

# {name}
"""


class SkillRouterTests(unittest.TestCase):
    def _write_skill(self, root: Path, name: str, description: str) -> None:
        path = root / name / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(SKILL_TEMPLATE.format(name=name, description=description), encoding="utf-8")

    def test_security_report_prompt_selects_required_reporting_skills_without_manual_invocation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plugin_root = root / "plugin"
            codex_home = root / "codex"
            for name in (
                "codex-security-direct",
                "starframe-codex-security-triage",
                "codex-security-protocol-enforcer",
                "responsible-disclosure",
                "random-writing-skill",
            ):
                self._write_skill(
                    codex_home / "skills",
                    name,
                    f"Use for {name.replace('-', ' ')} workflows and evidence.",
                )
            result = route_prompt(
                "This is a Codex Security safety issue. Research the bug bounty and report the vulnerability.",
                plugin_root,
                env={"CODEX_HOME": str(codex_home), "AGENTS_HOME": str(root / "missing")},
            )
            selected = {item.name for item in result.selected}
            self.assertTrue(
                {
                    "codex-security-direct",
                    "starframe-codex-security-triage",
                    "codex-security-protocol-enforcer",
                    "responsible-disclosure",
                }.issubset(selected)
            )
            self.assertIn("Do not ask the user to manually invoke skills", routing_context(result))

    def test_installed_skill_wins_over_repo_candidate_with_same_name(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            installed = root / "installed"
            candidate = root / "candidate"
            self._write_skill(installed, "demo", "Installed trusted demo skill.")
            self._write_skill(candidate, "demo", "Candidate demo skill.")
            skills, _, _ = discover_skills(
                (
                    ("repo-candidate", candidate, 100),
                    ("codex-installed", installed, 500),
                )
            )
            self.assertEqual(len(skills), 1)
            self.assertEqual(skills[0].source, "codex-installed")

    def test_repo_candidates_are_not_considered_without_explicit_opt_in(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plugin_root = root / "plugin"
            self._write_skill(plugin_root / "skill-candidates", "unadmitted", "Use for hidden candidate work.")
            result = route_prompt(
                "hidden candidate work",
                plugin_root,
                env={"CODEX_HOME": str(root / "missing-codex"), "AGENTS_HOME": str(root / "missing-agents")},
            )
            self.assertEqual(result.considered_count, 0)
            self.assertEqual(result.selected, ())

    def test_telemetry_separates_selection_from_actual_usage(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plugin_root = root / "plugin"
            codex_home = root / "codex"
            self._write_skill(codex_home / "skills", "demo", "Use for demo routing.")
            prompt = "demo routing password=do-not-store"
            result = route_prompt(
                prompt,
                plugin_root,
                env={"CODEX_HOME": str(codex_home), "AGENTS_HOME": str(root / "missing")},
            )
            telemetry = root / "events.jsonl"
            event = append_routing_event(
                telemetry,
                result,
                hook_input={
                    "session_id": "s1",
                    "turn_id": "t1",
                    "model": "gpt",
                    "cwd": "C:/private",
                    "prompt": prompt,
                },
                store_prompt=True,
            )
            self.assertEqual(event["visibility"], "USER_VISIBLE")
            self.assertNotIn("do-not-store", event["prompt_preview"])
            analytics = routing_analytics(telemetry)
            self.assertEqual(analytics["turns_selected_without_usage_receipt"], 1)
            append_usage_event(telemetry, session_id="s1", turn_id="t1", used_skills=["demo"])
            analytics = routing_analytics(telemetry)
            self.assertEqual(analytics["turns_selected_without_usage_receipt"], 0)
            self.assertEqual(analytics["skill_usage_counts"]["demo"], 1)
            self.assertEqual(len(load_routing_events(telemetry)), 2)

    def test_routing_event_carries_optional_model_route_when_supplied(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plugin_root = root / "plugin"
            codex_home = root / "codex"
            self._write_skill(codex_home / "skills", "demo", "Use for demo routing.")
            result = route_prompt(
                "demo routing",
                plugin_root,
                env={"CODEX_HOME": str(codex_home), "AGENTS_HOME": str(root / "missing")},
            )
            telemetry = root / "events.jsonl"
            event = append_routing_event(
                telemetry,
                result,
                hook_input={"session_id": "s1", "turn_id": "t1", "model": "gpt", "cwd": "C:/x"},
                model_route={"model_id": "qwen3-32b", "route": "pair-local"},
            )
            self.assertEqual(event["model_route"], {"model_id": "qwen3-32b", "route": "pair-local"})
            self.assertEqual(load_routing_events(telemetry)[0]["model_route"]["route"], "pair-local")
            # Analytics still runs over the event: the field is carried, not aggregated.
            self.assertEqual(routing_analytics(telemetry)["turns_observed"], 1)

    def test_routing_event_omits_model_route_when_not_supplied(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plugin_root = root / "plugin"
            codex_home = root / "codex"
            self._write_skill(codex_home / "skills", "demo", "Use for demo routing.")
            result = route_prompt(
                "demo routing",
                plugin_root,
                env={"CODEX_HOME": str(codex_home), "AGENTS_HOME": str(root / "missing")},
            )
            telemetry = root / "events.jsonl"
            event = append_routing_event(
                telemetry,
                result,
                hook_input={"session_id": "s1", "turn_id": "t1", "model": "gpt", "cwd": "C:/x"},
            )
            self.assertNotIn("model_route", event)
            # A malformed hook-supplied value is dropped, never stored half-formed.
            event_bad = append_routing_event(
                telemetry,
                result,
                hook_input={"session_id": "s1", "turn_id": "t2", "model": "gpt", "cwd": "C:/x",
                            "model_route": {"model_id": "qwen3-32b"}},
            )
            self.assertNotIn("model_route", event_bad)

    def test_mcp_tool_list_exposes_routing_full_capability_analytics_and_writes(self):
        from scripts import skill_router_mcp

        response = skill_router_mcp.handle_message({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        tools = response["result"]["tools"]
        names = {tool["name"] for tool in tools}
        self.assertEqual(
            names,
            {
                "skill_router_select",
                "skill_router_gate_skill",
                "skill_router_analytics",
                "skill_router_events",
                "skill_router_capability_analytics",
                "skill_router_capability_events",
                "skill_router_backfill_history",
                "skill_router_catalog",
                "skill_router_record_usage",
            },
        )
        read_only = {tool["name"]: tool["annotations"]["readOnlyHint"] for tool in tools}
        self.assertFalse(read_only["skill_router_record_usage"])
        self.assertFalse(read_only["skill_router_backfill_history"])
        self.assertTrue(
            all(
                read_only[name]
                for name in names
                if name not in {"skill_router_record_usage", "skill_router_backfill_history"}
            )
        )
        backfill = next(tool for tool in tools if tool["name"] == "skill_router_backfill_history")
        self.assertTrue(backfill["annotations"]["idempotentHint"])


if __name__ == "__main__":
    unittest.main()
