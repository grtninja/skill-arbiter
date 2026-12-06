import json
import tempfile
import unittest
from pathlib import Path

from skill_arbiter.capability_ledger import (
    append_post_tool_use_event,
    backfill_capability_history,
    capability_analytics,
    load_capability_events,
    normalize_history_record,
)
from skill_arbiter.skill_router import append_routing_event, append_usage_event, route_prompt


class CapabilityLedgerTests(unittest.TestCase):
    def test_post_tool_use_counts_github_as_connector_tool_call_not_as_skill_invocation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ledger = root / "capability-events.jsonl"
            event = append_post_tool_use_event(
                ledger,
                {
                    "hook_event_name": "PostToolUse",
                    "session_id": "session-1",
                    "turn_id": "turn-1",
                    "agent_id": "agent-1",
                    "agent_type": "root",
                    "model": "gpt-daybreak-blue-latest",
                    "cwd": "C:/private/repo",
                    "tool_use_id": "tool-001",
                    "tool_name": "GitHub.search",
                    "tool_input": {"query": "password=do-not-store"},
                    "tool_response": {"result": {"count": 3}},
                    "transcript_path": "C:/private/session.jsonl",
                    "permission_mode": "default",
                },
            )
            self.assertEqual(event["layer"], "connector_tool")
            self.assertEqual(event["provider_name"], "GitHub")
            self.assertEqual(event["operation_name"], "search")
            self.assertEqual(event["status"], "succeeded")
            serialized = json.dumps(event)
            self.assertNotIn("do-not-store", serialized)
            self.assertNotIn("C:/private", serialized)

            analytics = capability_analytics(ledger)
            self.assertEqual(analytics["connector_tool_calls_exact"], 1)
            self.assertEqual(analytics["skill_invocations_exact"], 0)
            self.assertEqual(analytics["tool_calls_by_provider"]["GitHub"], 1)
            self.assertEqual(analytics["capability_chain_events_exact"], 1)

    def test_same_tool_use_id_is_deduplicated_for_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = Path(directory) / "events.jsonl"
            payload = {
                "hook_event_name": "PostToolUse",
                "session_id": "s",
                "turn_id": "t",
                "model": "gpt",
                "cwd": "C:/repo",
                "tool_use_id": "same-call",
                "tool_name": "GitHub.fetch_file",
                "tool_input": {"path": "README.md"},
                "tool_response": {"content": "x"},
                "transcript_path": None,
                "permission_mode": "default",
            }
            append_post_tool_use_event(ledger, payload)
            append_post_tool_use_event(ledger, payload)
            self.assertEqual(len(load_capability_events(ledger)), 2)
            self.assertEqual(capability_analytics(ledger)["connector_tool_calls_exact"], 1)

    def test_official_codex_analytics_events_preserve_each_accounting_layer(self):
        skill = normalize_history_record(
            {
                "event_type": "skill_invocation",
                "skill_id": "local:github",
                "skill_name": "github",
                "event_params": {
                    "thread_id": "thread-1",
                    "session_id": "session-1",
                    "turn_id": "turn-1",
                    "skill_scope": "user",
                    "plugin_id": "skill-arbiter@test",
                    "invoke_type": "implicit",
                    "model_slug": "gpt-daybreak-blue-latest",
                },
            },
            source_id="capture:1",
        )
        plugin = normalize_history_record(
            {
                "event_type": "codex_plugin_used",
                "event_params": {
                    "thread_id": "thread-1",
                    "turn_id": "turn-1",
                    "plugin_id": "github@test",
                    "plugin_name": "GitHub",
                    "mcp_server_names": ["github"],
                    "model_slug": "gpt-daybreak-blue-latest",
                },
            },
            source_id="capture:2",
        )
        tool = normalize_history_record(
            {
                "event_type": "codex_mcp_tool_call_event",
                "event_params": {
                    "thread_id": "thread-1",
                    "turn_id": "turn-1",
                    "item_id": "mcp-1",
                    "mcp_server_name": "GitHub",
                    "tool_name": "search",
                    "status": "completed",
                    "plugin_id": "github@test",
                    "model_slug": "gpt-daybreak-blue-latest",
                },
            },
            source_id="capture:3",
        )
        self.assertEqual([item["layer"] for item in skill], ["skill_invocation"])
        self.assertEqual([item["layer"] for item in plugin], ["plugin_use"])
        self.assertEqual([item["layer"] for item in tool], ["connector_tool"])
        self.assertEqual(tool[0]["provider_name"], "GitHub")
        self.assertEqual(tool[0]["operation_name"], "search")

    def test_rollout_function_call_is_counted_when_analytics_capture_is_absent(self):
        events = normalize_history_record(
            {
                "timestamp": "2026-09-01T10:00:00Z",
                "type": "response_item",
                "payload": {
                    "type": "function_call",
                    "call_id": "call-1",
                    "name": "GitHub.create_file",
                    "arguments": "{\"path\":\"private\"}",
                },
            },
            source_id="rollout:1",
            session_id="session-r",
        )
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["layer"], "connector_tool")
        self.assertEqual(events[0]["provider_name"], "GitHub")
        self.assertEqual(events[0]["operation_name"], "create_file")
        self.assertEqual(events[0]["evidence_grade"], "rollout_exact_call")

    def test_turn_summary_contributes_only_unattributed_lower_bound_gap(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = Path(directory) / "events.jsonl"
            records = [
                {
                    "event_type": "codex_mcp_tool_call_event",
                    "event_params": {
                        "thread_id": "thread-1",
                        "session_id": "session-1",
                        "turn_id": "turn-1",
                        "item_id": "mcp-1",
                        "mcp_server_name": "GitHub",
                        "tool_name": "search",
                        "status": "completed",
                    },
                },
                {
                    "event_type": "codex_turn_event",
                    "event_params": {
                        "thread_id": "thread-1",
                        "session_id": "session-1",
                        "turn_id": "turn-1",
                        "total_tool_call_count": 5,
                        "mcp_tool_call_count": 5,
                        "model": "gpt",
                    },
                },
            ]
            for index, record in enumerate(records):
                for event in normalize_history_record(record, source_id=f"capture:{index}"):
                    with ledger.open("a", encoding="utf-8") as handle:
                        handle.write(json.dumps(event) + "\n")
            analytics = capability_analytics(ledger)
            self.assertEqual(analytics["connector_tool_calls_exact"], 1)
            self.assertEqual(analytics["summary_only_tool_calls_lower_bound"], 4)
            self.assertEqual(analytics["tool_calls_lower_bound"], 5)
            self.assertEqual(analytics["capability_chain_events_exact"], 1)

    def test_backfill_scans_history_and_is_incremental(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            history = root / "sessions"
            history.mkdir()
            rollout = history / "rollout.jsonl"
            rollout.write_text(
                json.dumps(
                    {
                        "timestamp": "2026-09-01T10:00:00Z",
                        "type": "response_item",
                        "payload": {
                            "type": "function_call",
                            "call_id": "call-1",
                            "name": "GitHub.search",
                            "arguments": "{}",
                        },
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            ledger = root / "capability-events.jsonl"
            state = root / "backfill-state.json"
            first = backfill_capability_history(ledger, [history], state_path=state)
            second = backfill_capability_history(ledger, [history], state_path=state)
            self.assertEqual(first["files_scanned"], 1)
            self.assertEqual(first["events_imported"], 1)
            self.assertEqual(second["files_scanned"], 0)
            self.assertEqual(second["events_imported"], 0)
            self.assertEqual(capability_analytics(ledger)["tool_calls_lower_bound"], 1)

    def test_tool_calls_without_skill_context_are_reported_as_efficiency_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            routing = root / "routing.jsonl"
            capability = root / "capability.jsonl"
            append_post_tool_use_event(
                capability,
                {
                    "hook_event_name": "PostToolUse",
                    "session_id": "s1",
                    "turn_id": "t1",
                    "model": "gpt",
                    "cwd": "C:/repo",
                    "tool_use_id": "g1",
                    "tool_name": "GitHub.search",
                    "tool_input": {},
                    "tool_response": {},
                    "transcript_path": None,
                    "permission_mode": "default",
                },
            )
            analytics = capability_analytics(capability, routing_path=routing)
            self.assertEqual(analytics["turns_with_tool_calls_but_no_skill_selection"], 1)
            self.assertEqual(analytics["tool_calls_without_skill_selection"], 1)

            plugin_root = root / "plugin"
            skill = plugin_root / "skills" / "github" / "SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text("---\nname: github\ndescription: Use GitHub tools.\n---\n", encoding="utf-8")
            result = route_prompt("Search GitHub", plugin_root, env={"CODEX_HOME": str(root / "missing"), "AGENTS_HOME": str(root / "missing2")})
            append_routing_event(routing, result, hook_input={"session_id": "s2", "turn_id": "t2", "model": "gpt", "cwd": "C:/repo", "prompt": "Search GitHub"})
            append_usage_event(routing, session_id="s2", turn_id="t2", used_skills=["github"])
            append_post_tool_use_event(
                capability,
                {
                    "hook_event_name": "PostToolUse",
                    "session_id": "s2",
                    "turn_id": "t2",
                    "model": "gpt",
                    "cwd": "C:/repo",
                    "tool_use_id": "g2",
                    "tool_name": "GitHub.fetch_file",
                    "tool_input": {},
                    "tool_response": {},
                    "transcript_path": None,
                    "permission_mode": "default",
                },
            )
            analytics = capability_analytics(capability, routing_path=routing)
            self.assertEqual(analytics["turns_with_tool_calls_but_no_skill_selection"], 1)
            self.assertEqual(analytics["tool_calls_without_skill_selection"], 1)
            self.assertEqual(analytics["tool_calls_with_skill_selection"], 1)


if __name__ == "__main__":
    unittest.main()
