from __future__ import annotations

from pathlib import Path
import unittest

REPO_ROOT = Path(__file__).resolve().parents[1]
MAIN = REPO_ROOT / "apps" / "nullclaw-desktop" / "electron" / "main.cjs"
LOADER = REPO_ROOT / "apps" / "nullclaw-desktop" / "electron" / "launchDesktop.cjs"
SHORTCUT_LOADER = REPO_ROOT / "scripts" / "launch_security_console.vbs"


class ConsoleCheckpointLoaderTests(unittest.TestCase):
    def test_single_instance_reuses_visible_console_and_publishes_checkpoint(self) -> None:
        text = MAIN.read_text(encoding="utf-8")
        self.assertIn("skill-arbiter-console-checkpoint/v1", text)
        self.assertIn("app.requestSingleInstanceLock()", text)
        self.assertIn("app.on('second-instance'", text)
        self.assertIn("restoreOrRevealConsole();", text)
        self.assertIn("publishConsoleCheckpoint", text)
        self.assertIn("checkpointWindowBounds", text)
        self.assertIn("mainWindow.maximize()", text)

    def test_canonical_loader_consumes_checkpoint_and_shortcut_targets_it(self) -> None:
        loader = LOADER.read_text(encoding="utf-8")
        shortcut = SHORTCUT_LOADER.read_text(encoding="utf-8")
        self.assertIn("readHealthyConsoleCheckpoint", loader)
        self.assertIn("SKILL_ARBITER_LAUNCH_CHECKPOINT", loader)
        self.assertIn("--checkpoint-aware-launch", loader)
        self.assertIn(r"\apps\nullclaw-desktop\electron\launchDesktop.cjs", shortcut)
        self.assertIn("ResolveNode", shortcut)
        self.assertNotIn("nullclaw_desktop.py", shortcut)


if __name__ == "__main__":
    unittest.main()
