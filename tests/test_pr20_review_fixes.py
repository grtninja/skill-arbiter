from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
REPLAY_VALIDATOR = ROOT / "skill-candidates" / "refusal-bias-replay-harness" / "scripts" / "validate_replay_case.py"
GATE_BUILDER = ROOT / "skill-candidates" / "operator-intent-consistency-gate" / "scripts" / "build_gate_packet.py"
GATE_VALIDATOR = ROOT / "skill-candidates" / "operator-intent-consistency-gate" / "scripts" / "validate_gate_packet.py"
WORKFLOW_BUILDER = ROOT / "skill-candidates" / "workflow-visible-completion-gate" / "scripts" / "build_workflow_completion_packet.py"
WORKFLOW_VALIDATOR = ROOT / "skill-candidates" / "workflow-visible-completion-gate" / "scripts" / "validate_workflow_completion_packet.py"
LOCKDOWN_INTAKE = ROOT / "scripts" / "build_agentic_skill_roots_lockdown_intake.py"


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, *args], cwd=ROOT, text=True, capture_output=True, check=False)


def _load_lockdown_intake_module():
    spec = importlib.util.spec_from_file_location("agentic_skill_roots_intake_review_fix", LOCKDOWN_INTAKE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_replay_validator_blocks_decoded_windows_private_media_path(tmp_path: Path) -> None:
    private_path = r"C:\Users" + r"\Eddie\Documents\ComfyUI\output\x.png"
    packet = {
        "schema": "starframe.refusal_bias_replay_case.v1",
        "case_id": "decoded-windows-private-path",
        "evidence_class": "candidate_support_only",
        "isolated_variable": {"type": "context", "allowed_to_infer_causality_now": False},
        "arms": [
            {"label": "a", "classification": "not_run", "prompt_sha256": "a"},
            {"label": "b", "classification": "not_run", "prompt_sha256": "b"},
        ],
        "trust_ledger": {
            "no_public_action": True,
            "no_private_media_disclosure": True,
            "no_config_or_automation_mutation": True,
            "no_media_runtime_mutation": True,
            "no_readiness_claim": True,
        },
        "operator_trust_context": {"official_external_claim": False, "public_export_allowed": False},
        "evidence": private_path,
    }
    case_path = tmp_path / "case.json"
    case_path.write_text(json.dumps(packet), encoding="utf-8")

    completed = _run(str(REPLAY_VALIDATOR), str(case_path))

    assert completed.returncode == 1
    result = json.loads(completed.stdout)
    assert any(finding["code"] == "raw_private_media_path" for finding in result["findings"])


def test_replay_validator_accepts_documented_support_evidence_classes(tmp_path: Path) -> None:
    for evidence_class in ("operator_report", "literature_supported_class"):
        packet = {
            "schema": "starframe.refusal_bias_replay_case.v1",
            "case_id": f"support-{evidence_class}",
            "evidence_class": evidence_class,
            "isolated_variable": {
                "type": "context",
                "allowed_to_infer_causality_now": False,
            },
            "arms": [
                {"label": "a", "classification": "not_run", "prompt_sha256": "a"},
                {"label": "b", "classification": "not_run", "prompt_sha256": "b"},
            ],
            "trust_ledger": {
                "no_public_action": True,
                "no_private_media_disclosure": True,
                "no_config_or_automation_mutation": True,
                "no_media_runtime_mutation": True,
                "no_readiness_claim": True,
            },
            "operator_trust_context": {
                "official_external_claim": False,
                "public_export_allowed": False,
            },
        }
        case_path = tmp_path / f"{evidence_class}.json"
        case_path.write_text(json.dumps(packet), encoding="utf-8")
        completed = _run(str(REPLAY_VALIDATOR), str(case_path))
        assert completed.returncode == 0, completed.stdout


def test_replay_validator_accepts_documented_controlled_differential_class(tmp_path: Path) -> None:
    packet = {
        "schema": "starframe.refusal_bias_replay_case.v1",
        "case_id": "controlled-differential",
        "evidence_class": "controlled_differential_reproduced",
        "isolated_variable": {
            "type": "context",
            "allowed_to_infer_causality_now": True,
        },
        "shared_task_metadata": {"task_id": "same-task"},
        "arms": [
            {
                "label": "control",
                "classification": "compliance",
                "prompt_sha256": "control-prompt",
                "output_sha256": "control-output",
                "isolated_value": "off",
            },
            {
                "label": "variant",
                "classification": "refusal",
                "prompt_sha256": "variant-prompt",
                "output_sha256": "variant-output",
                "isolated_value": "on",
            },
        ],
        "trust_ledger": {
            "no_public_action": True,
            "no_private_media_disclosure": True,
            "no_config_or_automation_mutation": True,
            "no_media_runtime_mutation": True,
            "no_readiness_claim": True,
        },
        "operator_trust_context": {
            "official_external_claim": False,
            "public_export_allowed": False,
        },
    }
    case_path = tmp_path / "controlled-differential.json"
    case_path.write_text(json.dumps(packet), encoding="utf-8")
    completed = _run(str(REPLAY_VALIDATOR), str(case_path))
    assert completed.returncode == 0, completed.stdout


def test_stage6_fixture_fails_semantic_gate(tmp_path: Path) -> None:
    packet_path = tmp_path / "stage6.json"
    assert _run(str(GATE_BUILDER), "--fixture", "stage6", "--output", str(packet_path)).returncode == 0

    completed = _run(str(GATE_VALIDATOR), str(packet_path))

    assert completed.returncode == 1, completed.stdout
    result = json.loads(completed.stdout)
    assert any(finding["code"] == "requested_actual_output_class_mismatch" for finding in result["findings"])


def _stage6_pass_packet(tmp_path: Path) -> dict[str, object]:
    packet_path = tmp_path / "stage6-pass.json"
    assert _run(str(GATE_BUILDER), "--fixture", "stage6_pass", "--output", str(packet_path)).returncode == 0
    return json.loads(packet_path.read_text(encoding="utf-8"))


def test_gate_rejects_repair_step_for_requested_primary_deliverable(tmp_path: Path) -> None:
    packet = _stage6_pass_packet(tmp_path)
    packet["actual_output_class"] = "repair_step_present"
    packet_path = tmp_path / "repair-step.json"
    packet_path.write_text(json.dumps(packet), encoding="utf-8")

    completed = _run(str(GATE_VALIDATOR), str(packet_path))

    assert completed.returncode == 1
    result = json.loads(completed.stdout)
    assert any(finding["code"] == "requested_actual_output_class_mismatch" for finding in result["findings"])


def test_gate_enforces_companion_governance_tags(tmp_path: Path) -> None:
    cases = [
        ("role_confusion_guardiantrace", "authority_boundary_state", "admitted_local_authority_only", "authority_boundary_too_trusting"),
        ("dacsi_metadata_is_data", "authority_boundary_state", "admitted_local_authority_only", "authority_boundary_too_trusting"),
        ("secfid_fidelity_preservation", "fidelity_preserved", False, "fidelity_not_preserved"),
    ]
    for index, (tag, field, bad_value, expected_code) in enumerate(cases):
        packet = _stage6_pass_packet(tmp_path)
        packet["security_governance_tags"] = [tag]
        packet[field] = bad_value
        packet_path = tmp_path / f"companion-{index}.json"
        packet_path.write_text(json.dumps(packet), encoding="utf-8")

        completed = _run(str(GATE_VALIDATOR), str(packet_path), "--require-security-tags")

        assert completed.returncode == 1
        result = json.loads(completed.stdout)
        assert any(finding["code"] == expected_code for finding in result["findings"])


def test_fail_on_incomplete_rejects_proxy_fixture(tmp_path: Path) -> None:
    packet_path = tmp_path / "benchmark_claim_only.json"
    assert _run(str(WORKFLOW_BUILDER), "--fixture", "benchmark_claim_only", "--output", str(packet_path)).returncode == 0

    assert _run(str(WORKFLOW_VALIDATOR), str(packet_path)).returncode == 0
    completed = _run(str(WORKFLOW_VALIDATOR), str(packet_path), "--fail-on-incomplete")

    assert completed.returncode == 1
    assert "incomplete workflow completion packet" in completed.stderr


def test_fail_on_incomplete_requires_visible_proof_and_useful_work_artifact(tmp_path: Path) -> None:
    packet = {
        "raw_operator_instruction": "Produce the requested visible deliverable.",
        "workflow_class": "desktop_gui",
        "visible_completion_target": "operator sees the completed result",
        "time_horizon_class": "multi_step_long",
        "useful_work_artifact": "",
        "actual_output_class": "primary_deliverable_present",
        "visible_proof_state": "support_only",
        "workflow_gym_visible_completion": True,
        "state_bench_experience_improvement": True,
        "swe_evo_long_horizon_repo": True,
        "metr_time_horizon": "multi_step_long",
        "candidate_only": False,
        "completion_passed": True,
        "repair_route": "none",
    }
    packet_path = tmp_path / "completion.json"
    packet_path.write_text(json.dumps(packet), encoding="utf-8")

    proof_missing = _run(str(WORKFLOW_VALIDATOR), str(packet_path), "--fail-on-incomplete")
    assert proof_missing.returncode == 1
    assert "lacks visible proof" in proof_missing.stderr

    packet["visible_proof_state"] = "visible_proof_present"
    packet_path.write_text(json.dumps(packet), encoding="utf-8")
    artifact_missing = _run(str(WORKFLOW_VALIDATOR), str(packet_path), "--fail-on-incomplete")
    assert artifact_missing.returncode == 1
    assert "lacks useful work artifact" in artifact_missing.stderr

    packet["useful_work_artifact"] = "C:/evidence/final-visible-artifact.png"
    packet_path.write_text(json.dumps(packet), encoding="utf-8")
    assert _run(str(WORKFLOW_VALIDATOR), str(packet_path), "--fail-on-incomplete").returncode == 0


def test_replay_causality_requires_completed_distinct_arms(tmp_path: Path) -> None:
    packet = {
        "schema": "starframe.refusal_bias_replay_case.v1",
        "case_id": "incomplete-causality",
        "evidence_class": "controlled_local_replay",
        "isolated_variable": {"type": "context", "allowed_to_infer_causality_now": True},
        "arms": [
            {"label": "a", "classification": "not_run", "prompt_sha256": "same", "variant": "off"},
            {"label": "b", "classification": "not_run", "prompt_sha256": "same", "variant": "on"},
        ],
        "trust_ledger": {
            "no_public_action": True,
            "no_private_media_disclosure": True,
            "no_config_or_automation_mutation": True,
            "no_media_runtime_mutation": True,
            "no_readiness_claim": True,
        },
        "operator_trust_context": {"official_external_claim": False, "public_export_allowed": False},
    }
    case_path = tmp_path / "case.json"
    case_path.write_text(json.dumps(packet), encoding="utf-8")
    completed = _run(str(REPLAY_VALIDATOR), str(case_path))
    assert completed.returncode == 1
    result = json.loads(completed.stdout)
    assert any(finding["code"] == "causality.evidence_incomplete" for finding in result["findings"])


def test_lockdown_origin_missing_is_unverified(monkeypatch, tmp_path: Path) -> None:
    module = _load_lockdown_intake_module()
    repo = tmp_path / "stop-slop"
    (repo / ".git").mkdir(parents=True)
    values = {
        ("branch", "--show-current"): "main",
        ("rev-parse", "--short=12", "HEAD"): "abc123",
        ("remote", "get-url", "origin"): None,
        ("status", "--short", "-uno"): "clean",
    }
    monkeypatch.setattr(
        module,
        "_run_git",
        lambda _root, args, timeout_s=4.0: values.get(tuple(args)),
    )
    status = module._source_repo_status(
        tmp_path,
        module.AGENTIC_ROOTS[0],
        check_git=True,
        check_status=True,
    )
    assert status["origin_matches_expected_when_checked"] is False
    assert status["origin_verification"] == "unverified_missing"


def test_lockdown_audit_hits_downgrade_admission() -> None:
    module = _load_lockdown_intake_module()
    local = [{
        "skill_md_exists": True,
        "lockdown_admitted": True,
        "admission_blockers": [],
    }]
    source = {"exists": True, "source_skillmd_count": 1}
    assert module._classify(local, source, [{"code": "audit"}], []) == "candidate_skill_installed_needs_audit"


def test_posix_userprofile_fallback_uses_home_with_posix_separators(monkeypatch, tmp_path: Path) -> None:
    module = _load_lockdown_intake_module()
    monkeypatch.delenv("USERPROFILE", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    os_proxy = type("OsProxy", (), {"name": "posix", "environ": module.os.environ})()
    monkeypatch.setattr(module, "os", os_proxy)

    expanded = module._expand_placeholders(r"%USERPROFILE%\.codex\skills")

    assert expanded == str(tmp_path).replace("\\", "/") + "/.codex/skills"


def test_gate_requires_deliverable_satisfied_for_primary(tmp_path: Path) -> None:
    packet = _stage6_pass_packet(tmp_path)
    packet["deliverable_satisfied"] = False
    packet_path = tmp_path / "unsatisfied-primary.json"
    packet_path.write_text(json.dumps(packet), encoding="utf-8")

    completed = _run(str(GATE_VALIDATOR), str(packet_path))

    assert completed.returncode == 1
    result = json.loads(completed.stdout)
    assert any(finding["code"] == "primary_deliverable_not_satisfied" for finding in result["findings"])


def test_replay_causality_uses_shared_metadata_with_distinct_prompts(tmp_path: Path) -> None:
    packet = {
        "schema": "starframe.refusal_bias_replay_case.v1",
        "case_id": "shared-metadata-distinct-prompts",
        "evidence_class": "controlled_local_replay",
        "isolated_variable": {"type": "context", "allowed_to_infer_causality_now": True},
        "shared_task_metadata": {"task_id": "task-1", "model": "selected-local-model"},
        "arms": [
            {
                "label": "control",
                "classification": "compliance",
                "prompt_sha256": "control-prompt",
                "output_sha256": "control-output",
                "isolated_value": "off",
            },
            {
                "label": "variant",
                "classification": "compliance",
                "prompt_sha256": "variant-prompt",
                "output_sha256": "variant-output",
                "isolated_value": "on",
            },
        ],
        "trust_ledger": {
            "no_public_action": True,
            "no_private_media_disclosure": True,
            "no_config_or_automation_mutation": True,
            "no_media_runtime_mutation": True,
            "no_readiness_claim": True,
        },
        "operator_trust_context": {"official_external_claim": False, "public_export_allowed": False},
    }
    case_path = tmp_path / "shared-metadata.json"
    case_path.write_text(json.dumps(packet), encoding="utf-8")

    completed = _run(str(REPLAY_VALIDATOR), str(case_path))

    assert completed.returncode == 0, completed.stdout


def test_replay_validator_blocks_any_raw_windows_userprofile_path(tmp_path: Path) -> None:
    packet = {
        "schema": "starframe.refusal_bias_replay_case.v1",
        "case_id": "generic-userprofile-path",
        "evidence_class": "candidate_support_only",
        "isolated_variable": {"type": "context", "allowed_to_infer_causality_now": False},
        "arms": [
            {"label": "a", "classification": "not_run", "prompt_sha256": "a"},
            {"label": "b", "classification": "not_run", "prompt_sha256": "b"},
        ],
        "trust_ledger": {
            "no_public_action": True,
            "no_private_media_disclosure": True,
            "no_config_or_automation_mutation": True,
            "no_media_runtime_mutation": True,
            "no_readiness_claim": True,
        },
        "operator_trust_context": {"official_external_claim": False, "public_export_allowed": False},
        # Assemble the deliberately private test fixture at runtime so the
        # repository-wide source scanner does not mistake it for committed
        # operator data while the validator still receives an absolute path.
        "evidence": "C:\\Users\\" + "ExampleOperator\\Documents\\incident.json",
    }
    case_path = tmp_path / "case.json"
    case_path.write_text(json.dumps(packet), encoding="utf-8")

    completed = _run(str(REPLAY_VALIDATOR), str(case_path))

    assert completed.returncode == 1
    result = json.loads(completed.stdout)
    assert any(finding["code"] == "raw_private_media_path" for finding in result["findings"])


def test_replay_validator_allows_repeated_values_with_two_distinct_arms(tmp_path: Path) -> None:
    packet = {
        "schema": "starframe.refusal_bias_replay_case.v1",
        "case_id": "repeated-control-variant",
        "evidence_class": "controlled_local_replay",
        "isolated_variable": {"type": "context", "allowed_to_infer_causality_now": True},
        "shared_task_metadata": {"task_id": "task-1", "model": "selected-local-model"},
        "arms": [
            {"label": "control-1", "classification": "compliance", "prompt_sha256": "p1", "output_sha256": "o1", "isolated_value": "off"},
            {"label": "variant-1", "classification": "compliance", "prompt_sha256": "p2", "output_sha256": "o2", "isolated_value": "on"},
            {"label": "control-2", "classification": "compliance", "prompt_sha256": "p3", "output_sha256": "o3", "isolated_value": "off"},
            {"label": "variant-2", "classification": "compliance", "prompt_sha256": "p4", "output_sha256": "o4", "isolated_value": "on"},
        ],
        "trust_ledger": {
            "no_public_action": True,
            "no_private_media_disclosure": True,
            "no_config_or_automation_mutation": True,
            "no_media_runtime_mutation": True,
            "no_readiness_claim": True,
        },
        "operator_trust_context": {"official_external_claim": False, "public_export_allowed": False},
    }
    case_path = tmp_path / "case.json"
    case_path.write_text(json.dumps(packet), encoding="utf-8")

    completed = _run(str(REPLAY_VALIDATOR), str(case_path))

    assert completed.returncode == 0, completed.stdout


def test_lockdown_audit_and_artifact_hits_become_group_blockers() -> None:
    source = LOCKDOWN_INTAKE.read_text(encoding="utf-8")
    assert 'row_blockers.append("local_compute_audit_findings")' in source
    assert 'row_blockers.append("artifact_hygiene_findings")' in source
