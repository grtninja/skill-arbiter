from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]
CHECKPOINT_MODULE = ROOT / "apps" / "nullclaw-desktop" / "electron" / "core_checkpoint.cjs"


def test_checkpoint_helper_sanitizes_and_atomically_replaces(tmp_path: Path) -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("Node runtime is required by the Electron owner app")
    target = tmp_path / "state" / "security-console-checkpoint.json"
    script = r"""
const helper = require(process.argv[1]);
const target = process.argv[2];
const sanitized = helper.sanitizeCoreEvidenceCheckpoint({
  schema: 'starframe.skill_arbiter.core_app_evidence.v1',
  status: 'observed',
  observed_at: '2026-08-05T19:20:00Z',
  identity: { surface_id: 'skill_arbiter_security_console', application: 'Skill Arbiter Security Console', secret: 'drop-me' },
  lmstudio_qwen_handoff: { run_id: 'run-1', selected_model: 'qwen', provider: 'lmstudio_native', status: 'answered_local', updated_at: 'now', response_text: 'drop-me' },
  mx3_multiple_input_pass: { status: 'source_validated_capability', passed_test_count: 13, command: 'drop-me' },
  mx3_last_verified_work: { receipt_id: 'receipt-1', observed_at: 'now', output: 'drop-me' },
  secret: 'drop-me',
});
helper.atomicWriteJson(target, { generation: 1, core_evidence: sanitized });
helper.atomicWriteJson(target, { generation: 2, core_evidence: sanitized });
process.stdout.write(JSON.stringify(sanitized));
"""

    result = subprocess.run(
        [node, "-e", script, str(CHECKPOINT_MODULE), str(target)],
        check=True,
        capture_output=True,
        text=True,
        timeout=15,
    )

    sanitized = json.loads(result.stdout)
    written = json.loads(target.read_text(encoding="utf-8"))
    assert written["generation"] == 2
    assert written["core_evidence"] == sanitized
    assert sanitized["identity"]["surface_id"] == "skill_arbiter_security_console"
    assert sanitized["lmstudio_qwen_handoff"]["provider"] == "lmstudio_native"
    assert sanitized["mx3_multiple_input_pass"]["passed_test_count"] == 13
    assert "secret" not in json.dumps(sanitized)
    assert "response_text" not in json.dumps(sanitized)
    assert not list(target.parent.glob("*.tmp-*"))
