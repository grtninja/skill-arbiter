from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
import unittest
from unittest import mock

from skill_arbiter.privacy_policy import scan_repo
from skill_arbiter.self_governance import run_self_governance_scan


def _init_repo(root: Path) -> None:
    subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True, text=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=root, check=True, capture_output=True, text=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=root, check=True, capture_output=True, text=True)


class PrivacyPolicyTests(unittest.TestCase):
    def test_scan_repo_blocks_private_local_only_surfaces(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            private_root = root / "skill_arbiter" / "private" / "sealed_extension"
            private_root.mkdir(parents=True, exist_ok=True)
            (private_root / "contracts.py").write_text("TOP_SECRET_LOCAL_ONLY = True\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=root, check=True, capture_output=True, text=True)

            result = scan_repo(root)

            self.assertFalse(result.passed)
            kinds = {item.kind for item in result.findings}
            self.assertIn("local-only-private-surface", kinds)

    def test_scan_repo_flags_private_paths_and_repo_identifiers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            repo_name = "Falcon" + "-Sandbox"
            drive_root = "C:/" + "Users/"
            user_name = "Test" + "User"
            abs_repo_path = f"{drive_root}{user_name}/Documents/GitHub/{repo_name}"
            skill_dir = root / "skill-candidates" / "demo-skill"
            skill_dir.mkdir(parents=True, exist_ok=True)
            (skill_dir / "SKILL.md").write_text(
                "\n".join(
                    [
                        "---",
                        "name: demo-skill",
                        f"description: Diagnose behavior in {repo_name}.",
                        "---",
                        "",
                        f"Run from `{repo_name}` root:",
                        f'Open "{abs_repo_path}".',
                        "",
                    ]
                ),
                encoding="utf-8",
            )
            subprocess.run(["git", "add", "."], cwd=root, check=True, capture_output=True, text=True)

            result = scan_repo(root)

            self.assertFalse(result.passed)
            kinds = {item.kind for item in result.findings}
            self.assertIn("private-repo-identifier", kinds)
            self.assertIn("user-absolute-path", kinds)
            self.assertIn("repo-placeholder-required", kinds)

    def test_scan_repo_can_include_untracked_candidate_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            skill_dir = root / "skill-candidates" / "incoming-skill"
            skill_dir.mkdir(parents=True, exist_ok=True)
            private_root = "G:" + "\\GitHub\\_third_party_reference\\openclaw"
            (skill_dir / "SKILL.md").write_text(
                "\n".join(
                    [
                        "---",
                        "name: incoming-skill",
                        (
                            'third_party_reference: "OpenClaw public-shape rewrite; '
                            f'staged from {private_root}"'
                        ),
                        "---",
                        "",
                    ]
                ),
                encoding="utf-8",
            )

            tracked_only = scan_repo(root)
            with_untracked = scan_repo(root, include_untracked=True)

            self.assertTrue(tracked_only.passed)
            self.assertEqual(tracked_only.scope, "tracked-files")
            self.assertFalse(with_untracked.passed)
            self.assertEqual(with_untracked.scope, "tracked-and-untracked-files")
            self.assertIn(
                "private-repo-identifier",
                {item.kind for item in with_untracked.findings},
            )

    def test_staged_scan_can_include_untracked_candidate_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            staged_dir = root / "docs"
            staged_dir.mkdir(parents=True, exist_ok=True)
            (staged_dir / "safe.md").write_text("safe tracked docs\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=root, check=True, capture_output=True, text=True)
            skill_dir = root / "skill-candidates" / "incoming-skill"
            skill_dir.mkdir(parents=True, exist_ok=True)
            private_root = "G:" + "\\GitHub\\_third_party_reference\\openclaw"
            (skill_dir / "SKILL.md").write_text(
                "\n".join(
                    [
                        "---",
                        "name: incoming-skill",
                        f'third_party_reference: "staged from {private_root}"',
                        "---",
                        "",
                    ]
                ),
                encoding="utf-8",
            )

            staged_only = scan_repo(root, staged=True)
            staged_with_untracked = scan_repo(root, staged=True, include_untracked=True)

            self.assertTrue(staged_only.passed)
            self.assertEqual(staged_only.scope, "staged-files")
            self.assertFalse(staged_with_untracked.passed)
            self.assertEqual(staged_with_untracked.scope, "staged-files")
            self.assertIn(
                "private-repo-identifier",
                {item.kind for item in staged_with_untracked.findings},
            )


    def test_self_governance_scan_flags_browser_launch_and_hidden_processes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            scripts_dir = root / "scripts"
            scripts_dir.mkdir(parents=True, exist_ok=True)
            (scripts_dir / "bad_launch.py").write_text(
                "\n".join(
                    [
                        "import subprocess",
                        "import webbrowser",
                        "webbrowser.open('https://example.com')",
                        "subprocess.Popen(['python', 'worker.py'], creationflags=subprocess.CREATE_NO_WINDOW)",
                        "",
                    ]
                ),
                encoding="utf-8",
            )
            subprocess.run(["git", "add", "."], cwd=root, check=True, capture_output=True, text=True)

            payload = run_self_governance_scan(root)

            self.assertFalse(payload["passed"])
            codes = {item["code"] for item in payload["findings"]}
            self.assertIn("browser_autolaunch", codes)
            self.assertIn("hidden_process_launch", codes)

    def test_self_governance_scan_flags_shell_wrapped_desktop_launch_docs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            (root / "README.md").write_text(
                "Launch with:\n"
                "powershell -ExecutionPolicy Bypass -File .\\scripts\\start_security_console.ps1\n",
                encoding="utf-8",
            )
            subprocess.run(["git", "add", "."], cwd=root, check=True, capture_output=True, text=True)

            payload = run_self_governance_scan(root)

            self.assertFalse(payload["passed"])
            codes = {item["code"] for item in payload["findings"]}
            self.assertIn("shell_wrapped_desktop_launch", codes)

    def test_self_governance_scan_reuses_provided_privacy_result(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            privacy = mock.Mock(passed=True, findings=[])
            with mock.patch("skill_arbiter.self_governance.scan_repo", side_effect=AssertionError("unexpected rescan")):
                payload = run_self_governance_scan(root, privacy=privacy)

            self.assertTrue(payload["passed"])
            self.assertTrue(payload["privacy_passed"])


if __name__ == "__main__":
    unittest.main()
