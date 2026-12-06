import json
import tempfile
import unittest
from pathlib import Path

from skill_arbiter.capability_history import (
    backfill_capability_history,
    normalize_history_record,
)
from skill_arbiter.capability_ledger import capability_analytics


class CapabilityCaptureShapeTests(unittest.TestCase):
    def test_batched_codex_analytics_capture_yields_each_event(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            capture = root / "analytics-events.jsonl"
            capture.write_text(
                json.dumps(
                    {
                        "events": [
                            {
                                "event_type": "skill_invocation",
                                "skill_id": "local:github",
                                "skill_name": "github",
                                "event_params": {
                                    "session_id": "s1",
                                    "thread_id": "th1",
                                    "turn_id": "t1",
                                    "invoke_type": "implicit",
                                },
                            },
                            {
                                "event_type": "codex_mcp_tool_call_event",
                                "event_params": {
                                    "session_id": "s1",
                                    "thread_id": "th1",
                                    "turn_id": "t1",
                                    "item_id": "mcp-1",
                                    "mcp_server_name": "GitHub",
                                    "mcp_tool_name": "search",
                                    "terminal_status": "completed",
                                    "plugin_id": "github@test",
                                    "connector_id": "connector-github",
                                },
                            },
                        ]
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            ledger = root / "capability-events.jsonl"
            result = backfill_capability_history(
                ledger,
                [capture],
                state_path=root / "state.json",
            )
            self.assertEqual(result["events_imported"], 2)
            analytics = capability_analytics(ledger)
            self.assertEqual(analytics["skill_invocations_exact"], 1)
            self.assertEqual(analytics["connector_tool_calls_exact"], 1)
            self.assertEqual(analytics["tool_calls_by_provider"]["GitHub"], 1)
            self.assertEqual(analytics["tool_calls_by_operation"]["GitHub.search"], 1)

    def test_chatgpt_style_recipient_call_is_backfillable_as_exact_transcript_tool_call(self):
        events = normalize_history_record(
            {
                "role": "assistant",
                "recipient": "GitHub.fetch_file",
                "id": "assistant-tool-1",
                "content": {"repository_full_name": "private/repo", "path": "secret"},
                "timestamp": "2026-09-01T10:00:00Z",
                "session_id": "chat-session",
                "turn_id": "chat-turn",
            },
            source_id="chatgpt-export:1",
        )
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["source_kind"], "chatgpt_transcript")
        self.assertEqual(events[0]["evidence_grade"], "transcript_exact_call")
        self.assertEqual(events[0]["provider_name"], "GitHub")
        self.assertEqual(events[0]["operation_name"], "fetch_file")
        self.assertIsNotNone(events[0]["input_sha256"])
        self.assertNotIn("private/repo", json.dumps(events[0]))

    def test_openai_style_tool_calls_array_is_backfillable(self):
        events = normalize_history_record(
            {
                "role": "assistant",
                "session_id": "chat-session",
                "turn_id": "chat-turn",
                "tool_calls": [
                    {
                        "id": "call-1",
                        "type": "function",
                        "function": {
                            "name": "GitHub.search_repositories",
                            "arguments": "{\"query\":\"private\"}",
                        },
                    }
                ],
            },
            source_id="chatgpt-export:2",
        )
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["provider_name"], "GitHub")
        self.assertEqual(events[0]["operation_name"], "search_repositories")
        self.assertEqual(events[0]["tool_use_id"], "call-1")


if __name__ == "__main__":
    unittest.main()
