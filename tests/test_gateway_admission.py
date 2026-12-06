import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from skill_arbiter.gateway_admission import gate_prompt, gate_skills  # noqa: E402


def _skill_dir(root: Path, name: str, description: str) -> None:
    target = root / name
    target.mkdir(parents=True, exist_ok=True)
    (target / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {description}\n---\n\n{description}\n",
        encoding="utf-8",
    )


class GatewayAdmissionTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        base = Path(self._tmp.name)
        self.plugin_root = base / "plugin"
        self.empty_home = base / "empty-home"
        self.empty_home.mkdir()
        _skill_dir(self.plugin_root / "skills", "gateway-admitted-skill", "Helps with gateway admission testing tasks")
        _skill_dir(self.plugin_root / "skill-candidates", "candidate-only-skill", "A candidate that was never admitted or installed")
        self.env = {
            "CODEX_HOME": str(self.empty_home / ".codex"),
            "AGENTS_HOME": str(self.empty_home / ".agents"),
        }

    def test_admitted_installed_skill_may_run(self) -> None:
        verdict = gate_skills(["gateway-admitted-skill"], self.plugin_root, env=self.env)
        self.assertTrue(verdict.all_admitted)
        self.assertEqual(len(verdict.admitted), 1)
        self.assertEqual(verdict.admitted[0].name, "gateway-admitted-skill")
        self.assertEqual(verdict.admitted[0].source, "plugin")
        self.assertEqual(verdict.denied, ())

    def test_unknown_skill_is_denied_fail_closed(self) -> None:
        verdict = gate_skills(["no-such-skill"], self.plugin_root, env=self.env)
        self.assertFalse(verdict.all_admitted)
        self.assertEqual(len(verdict.denied), 1)
        self.assertEqual(verdict.denied[0].name, "no-such-skill")
        self.assertFalse(verdict.denied[0].admitted)

    def test_candidate_only_skill_is_denied_until_installed(self) -> None:
        verdict = gate_skills(["candidate-only-skill"], self.plugin_root, env=self.env)
        self.assertFalse(verdict.all_admitted)
        self.assertEqual([item.name for item in verdict.denied], ["candidate-only-skill"])

    def test_empty_catalog_denies_everything(self) -> None:
        empty_root = Path(self._tmp.name) / "empty-plugin"
        empty_root.mkdir()
        verdict = gate_skills(["anything"], empty_root, env=self.env)
        self.assertFalse(verdict.all_admitted)
        self.assertEqual(verdict.considered_count, 0)

    def test_matching_is_case_insensitive_but_not_fuzzy(self) -> None:
        verdict = gate_skills(["Gateway-Admitted-Skill"], self.plugin_root, env=self.env)
        self.assertTrue(verdict.all_admitted)
        fuzzy = gate_skills(["gateway-admitted"], self.plugin_root, env=self.env)
        self.assertFalse(fuzzy.all_admitted)

    def test_mixed_request_denies_the_whole_request(self) -> None:
        verdict = gate_skills(["gateway-admitted-skill", "no-such-skill"], self.plugin_root, env=self.env)
        self.assertFalse(verdict.all_admitted)
        self.assertEqual(len(verdict.admitted), 1)
        self.assertEqual(len(verdict.denied), 1)

    def test_gate_prompt_selects_only_admitted_and_blocks_unadmitted_request(self) -> None:
        blocked = gate_prompt(
            "gateway admission testing tasks",
            self.plugin_root,
            env=self.env,
            requested_skills=["candidate-only-skill"],
        )
        self.assertFalse(blocked["may_proceed"])
        self.assertEqual([item["name"] for item in blocked["requested"]["denied"]], ["candidate-only-skill"])
        allowed = gate_prompt(
            "gateway admission testing tasks",
            self.plugin_root,
            env=self.env,
            requested_skills=["gateway-admitted-skill"],
        )
        self.assertTrue(allowed["may_proceed"])
        self.assertTrue(allowed["selected_are_admitted"])

    def test_mcp_gate_tool_admits_and_denies(self) -> None:
        import scripts.skill_router_mcp as mcp

        with mock.patch.object(mcp, "PLUGIN_ROOT", self.plugin_root), mock.patch.dict(
            os.environ, self.env, clear=False
        ):
            admitted = mcp.handle_message(
                {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                 "params": {"name": "skill_router_gate_skill", "arguments": {"skill": "gateway-admitted-skill"}}}
            )
            denied = mcp.handle_message(
                {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                 "params": {"name": "skill_router_gate_skill", "arguments": {"skills": ["no-such-skill"]}}}
            )
        self.assertFalse(admitted["result"]["isError"])
        self.assertTrue(admitted["result"]["structuredContent"]["all_admitted"])
        self.assertFalse(denied["result"]["structuredContent"]["all_admitted"])
        names = [item["name"] for item in mcp.handle_message(
            {"jsonrpc": "2.0", "id": 3, "method": "tools/list", "params": {}})["result"]["tools"]]
        self.assertIn("skill_router_gate_skill", names)

    def test_hook_subprocess_exit_codes(self) -> None:
        hook = REPO_ROOT / "hooks" / "gateway_prompt_gate.py"
        env = dict(os.environ, **self.env)
        admitted = subprocess.run(
            [sys.executable, str(hook), str(self.plugin_root)],
            input=json.dumps({"prompt": "gateway admission testing tasks", "requested_skills": ["gateway-admitted-skill"]}),
            capture_output=True, text=True, env=env, check=False,
        )
        self.assertEqual(admitted.returncode, 0, admitted.stderr)
        self.assertTrue(json.loads(admitted.stdout)["may_proceed"])
        denied = subprocess.run(
            [sys.executable, str(hook), str(self.plugin_root)],
            input=json.dumps({"prompt": "gateway admission testing tasks", "requested_skills": ["no-such-skill"]}),
            capture_output=True, text=True, env=env, check=False,
        )
        self.assertEqual(denied.returncode, 2, denied.stderr)
        self.assertFalse(json.loads(denied.stdout)["may_proceed"])
        malformed = subprocess.run(
            [sys.executable, str(hook), str(self.plugin_root)],
            input="not json",
            capture_output=True, text=True, env=env, check=False,
        )
        self.assertEqual(malformed.returncode, 1, malformed.stderr)
        self.assertFalse(json.loads(malformed.stdout)["may_proceed"])


if __name__ == "__main__":
    unittest.main()
