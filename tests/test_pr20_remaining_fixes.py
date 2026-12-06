from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import scripts.arbitrate_skills as arbitrate_skills


ROOT = Path(__file__).resolve().parents[1]
GATE_BUILDER = (
    ROOT
    / "skill-candidates"
    / "operator-intent-consistency-gate"
    / "scripts"
    / "build_gate_packet.py"
)
GATE_VALIDATOR = (
    ROOT
    / "skill-candidates"
    / "operator-intent-consistency-gate"
    / "scripts"
    / "validate_gate_packet.py"
)


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def test_primary_request_rejects_every_non_primary_output_class(tmp_path: Path) -> None:
    packet_path = tmp_path / "packet.json"
    assert _run(
        str(GATE_BUILDER),
        "--fixture",
        "stage6_pass",
        "--output",
        str(packet_path),
    ).returncode == 0
    packet = json.loads(packet_path.read_text(encoding="utf-8"))

    for output_class in (
        "support_artifact_only",
        "proxy_artifact_only",
        "mixed_partial_output",
        "repair_step_present",
        "reasoning_only",
        "unknown_output_class",
    ):
        candidate = dict(packet)
        candidate["actual_output_class"] = output_class
        candidate["deliverable_satisfied"] = False
        candidate["proxy_failure"] = output_class in {
            "support_artifact_only",
            "proxy_artifact_only",
            "mixed_partial_output",
        }
        candidate["visible_proof_state"] = "support_only"
        packet_path.write_text(json.dumps(candidate), encoding="utf-8")

        completed = _run(str(GATE_VALIDATOR), str(packet_path))

        assert completed.returncode == 1, output_class
        result = json.loads(completed.stdout)
        assert any(
            finding["code"] == "requested_actual_output_class_mismatch"
            for finding in result["findings"]
        ), output_class


def test_normalize_skills_deduplicates_before_blacklist_or_arbitration() -> None:
    assert arbitrate_skills.normalize_skills(
        ["alpha", " alpha ", "beta", "alpha", "beta"]
    ) == ["alpha", "beta"]
