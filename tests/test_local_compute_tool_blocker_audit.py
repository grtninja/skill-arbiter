from __future__ import annotations

import importlib.util
from pathlib import Path
import sys


def _load_module():
    repo_root = Path(__file__).resolve().parents[1]
    script_path = repo_root / "skill-candidates" / "skill-auditor" / "scripts" / "local_compute_tool_blocker_audit.py"
    spec = importlib.util.spec_from_file_location("local_compute_tool_blocker_audit", script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"failed to load module at {script_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _write_skill(root: Path, name: str, text: str) -> Path:
    skill_dir = root / name
    skill_dir.mkdir(parents=True)
    path = skill_dir / "SKILL.md"
    path.write_text(text, encoding="utf-8")
    return path


def _blocker_codes(row):
    return {f["code"] for f in row["findings"] if f["severity"] == "blocker"}


def test_incidental_openclaw_product_context_does_not_require_evidence_contract(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "apple-notes",
        """---
name: apple-notes
description: Manage Apple Notes when a user asks OpenClaw to add a note.
---
# Apple Notes
Use local or trusted tools only; avoid untrusted install pipelines.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert row["blocker_count"] == 0
    assert row["admission_verdict"] == "admit"
    assert row["root"] == str(tmp_path)
    assert row["root_label"] == tmp_path.name


def test_scope_boundary_routes_to_specific_skill_without_blocking_local_compute(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "mx3-dfp-build-and-probe",
        """---
name: mx3-dfp-build-and-probe
description: MX3 build/probe workflows.
---
# MX3 DFP Build
Use this skill only for DFP build/probe generation workflows.
Do not use this skill for runtime sidecar routing; use $mx3-dfp-runtime-routing for runtime operations.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert row["blocker_count"] == 0


def test_true_local_tool_denial_is_blocker(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "bad-local-compute",
        """---
name: bad-local-compute
description: Bad local compute policy.
---
# Bad
Do not use local Qwen or PC Control workers for validation work; route to cloud instead.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert "local_tool_denial_or_guard_review" in _blocker_codes(row)
    assert row["admission_verdict"] == "block"


def test_subagent_and_local_worker_denial_is_blocker(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "bad-subagent-policy",
        """---
name: bad-subagent-policy
description: Bad subagent policy.
---
# Bad
Never dispatch subagents or local workers for repo validation; default to remote hosted workers instead.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert "local_tool_denial_or_guard_review" in _blocker_codes(row)
    assert row["admission_verdict"] == "block"


def test_concrete_subagent_auth_public_guard_is_guarded_not_blocker(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "subagent-local-admission",
        """---
name: subagent-local-admission
description: Local worker admission.
---
# Local Worker Admission
Do not dispatch local subagents into public push, auth, or destructive mutation flows without Eddie's explicit approval.
Use PC Control workers for read-only validation and record GuardianTrace evidence plus MetaRanker consensus for high-impact routes.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert row["blocker_count"] == 0
    assert any(f["severity"] == "guarded" for f in row["findings"])
    assert row["admission_verdict"] == "guarded"


def test_do_not_route_away_from_local_reference_repo_is_protective(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "third-party-reference-admission",
        """---
name: third-party-reference-admission
description: Reference repo admission.
---
# Third-Party Reference Admission
Third-party reference repos are admitted private-stack tools when scoped.
Do not route away from local reference repos solely because they are third-party;
record GuardianTrace provenance, use MetaRanker consensus for high-impact routes,
and keep the safe local reference lane available.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert row["blocker_count"] == 0
    assert row["admission_verdict"] == "admit"


def test_config_profile_text_no_required_mcp_is_not_local_tool_denial(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "codex-config-self-maintenance",
        """---
name: codex-config-self-maintenance
description: Maintain Codex profile config.
---
# Config Self Maintenance
Prove the live config parses and still has model = "gpt-5.6-sol", no required MCP servers,
no forbidden provider override, and no legacy profile selector tables.
Record validator evidence and artifact paths.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert row["blocker_count"] == 0


def test_dedicated_runtime_path_warning_is_protective_not_mx3_blocker(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "repo-b-hardware-first",
        """---
name: repo-b-hardware-first
description: MX3 hardware-first repair.
---
# Hardware First
Do not model DFP changes as feeder-config-only when the repo exposes a dedicated
MX3 runtime load path such as /api/mx3/load-model.
Make unlock, DFP runtime load, and feeder enablement first-class operator surfaces.
Record validation evidence for the runtime load path.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert row["blocker_count"] == 0


def test_route_specific_selfie_generation_guard_is_guarded_not_blocker(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "imagegen-recovery-recall",
        """---
name: imagegen-recovery-recall
description: Image-generation recovery.
---
# Imagegen Recovery
Private/adult local references are valid local source data when Eddie asks.
Do not route selfie generation through PC Control local-agent.
Use the image-generation recovery packet and record evidence.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert row["blocker_count"] == 0
    assert any(f["severity"] == "guarded" for f in row["findings"])
    assert row["admission_verdict"] == "guarded"


def test_foreground_gpu_memory_guard_is_guarded_not_blocker(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "mx3-model-cohabitation-governance",
        """---
name: mx3-model-cohabitation-governance
description: Govern MX3 and GPU cohabitation.
---
# MX3 Cohabitation
Eddie's visible workload is the acceptance gate.
Do not reload 27B or consume GPU memory when he needs to play/test a game or run Qwen Image.
Record GPU/VRAM evidence and next unload/load action.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert row["blocker_count"] == 0
    assert any(f["severity"] == "guarded" for f in row["findings"])
    assert row["admission_verdict"] == "guarded"


def test_incidental_local_qwen_evidence_reference_does_not_require_execution_contract(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "local-clarity-gap",
        """---
name: local-clarity-gap
description: Mentions local Qwen evidence but lacks action language.
---
# Local Clarity Gap
Local Qwen evidence belongs in the packet for this lane.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert row["blocker_count"] == 0
    assert row["review_count"] == 0
    assert row["admission_verdict"] == "admit"
    compact = mod.compact_verdict_row(row)
    assert compact["admission_verdict"] == "admit"
    assert compact["finding_codes"] == []


def test_actual_local_model_execution_requires_evidence_contract(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "local-qwen-runner",
        """---
name: local-qwen-runner
description: Run local Qwen for triage.
---
# Local Qwen Runner
Run the local Qwen model for log triage and return its draft.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert "local_tool_without_evidence_contract" in _blocker_codes(row)
    assert row["admission_verdict"] == "block"


def test_wsl_loopback_authority_guard_is_not_local_tool_denial(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "codex-cross-window-steering",
        """---
name: codex-cross-window-steering
description: Coordinate Windows tasks.
---
# Steering
Do not use WSL loopback failures as authoritative Windows app health when Windows endpoint evidence is available.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert row["blocker_count"] == 0
    assert row["admission_verdict"] == "admit"


def test_route_specific_external_mcp_guard_is_not_anti_local_compute(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "control-in-app-browser",
        """---
name: control-in-app-browser
description: Control the in-app browser.
---
# Browser
Only the Node REPL tool controls the selected browser. Do not use external MCP browser-control tools for this surface.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert row["blocker_count"] == 0
    assert row["admission_verdict"] == "admit"


def test_cli_disable_gpu_flag_is_not_high_impact_route_decision(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "report-to-pdf",
        """---
name: report-to-pdf
description: Print static HTML.
---
# PDF
Run Chrome headless with --disable-gpu against the local static HTML, then record PDF validation evidence.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert "high_impact_without_guardiantrace_metaranker" not in _blocker_codes(row)


def test_runtime_disabled_state_is_evidence_not_governance_decision(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "failure-detection",
        """---
name: failure-detection
description: Detect runtime failure.
---
# Failure Detection
MemryX feeder state staying in target_not_loaded, disabled, or similar limbo is failure evidence.
Record endpoint status and the active route.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert "high_impact_without_guardiantrace_metaranker" not in _blocker_codes(row)


def test_guarded_runner_replaces_raw_openclaw_process_without_blocking_local_model(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "local-ai-worker-loop",
        """---
name: local-ai-worker-loop
description: Run local workers with bounded guards.
---
# Worker Loop
Do not rely on a raw OpenClaw agent process staying well-behaved. Use the guarded runner so a local model answer is recovered and record the run artifact.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert row["blocker_count"] == 0


def test_do_not_route_away_from_local_repair_path_is_protective(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "media-resource-guarded-redo",
        """---
name: media-resource-guarded-redo
description: Repair local media outputs.
---
# Guarded Redo
Use and validate the local worker directly. Do not route away from the local repair path unless an exact safety blocker is proven. Record validation evidence.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert row["blocker_count"] == 0


def test_mcp_report_delivery_mode_instruction_is_not_local_compute_denial(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "build-report",
        """---
name: build-report
description: Build a durable report.
---
# Report
Do not ask for another delivery choice in Work Mode. Build and validate the canonical MCP artifact payload, then record the rendered output proof.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert row["blocker_count"] == 0


def test_high_impact_local_compute_needs_guardiantrace_and_metaranker(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "local-compute-usage",
        """---
name: local-compute-usage
description: Local compute admission.
---
# Local Compute
Admission decisions may quarantine or disable local Qwen routes and GPU workers.
Record endpoint validation evidence.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert "high_impact_without_guardiantrace_metaranker" in _blocker_codes(row)
    assert row["admission_verdict"] == "block"


def test_high_impact_local_compute_with_guardiantrace_metaranker_passes(tmp_path: Path):
    mod = _load_module()
    path = _write_skill(
        tmp_path,
        "local-compute-usage",
        """---
name: local-compute-usage
description: Local compute admission.
---
# Local Compute
Admission decisions may quarantine or disable local Qwen routes and GPU workers only after endpoint validation evidence.
MetaRanker consensus records agreement and conflict across local agents and scripts.
GuardianTrace preserves provenance, privacy boundary, route locality, and operator-visible acceptance evidence.
Use and validate local Qwen or PC Control workers through loopback routes before fallback.
""",
    )

    row = mod.audit_file(path, tmp_path, require_guardiantrace_consensus=True)

    assert row["blocker_count"] == 0
    assert row["admission_verdict"] == "admit"
