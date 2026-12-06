from __future__ import annotations

from pathlib import Path

import pytest

from skill_arbiter.skill_usage import record_usage, status_payload, verify_execution_receipt


def test_real_invocation_receipt_is_counted_once(tmp_path: Path) -> None:
    path = tmp_path / "skill-usage.json"
    first = record_usage(
        skill_id="skill-hub",
        operation="invoke",
        source="pc_control_skill_frontdoor",
        invocation_id="invoke-1",
        instruction_sha256="a" * 64,
        actor="pc-control",
        task_id="task-1",
        phase="invoked",
        governance_outcome="unverified",
        evidence=["catalog_generation:test"],
        path=path,
    )
    duplicate = record_usage(
        skill_id="skill-hub",
        operation="invoke",
        source="pc_control_skill_frontdoor",
        invocation_id="invoke-1",
        instruction_sha256="a" * 64,
        actor="pc-control",
        task_id="task-1",
        phase="invoked",
        governance_outcome="unverified",
        path=path,
    )

    assert first["written"] is True
    assert duplicate["duplicate"] is True
    status = status_payload(path=path)
    assert status["event_count"] == 1
    assert status["used_skill_count"] == 1
    assert status["top_used_skills"][0]["skill_id"] == "skill-hub"
    assert status["top_used_skills"][0]["compliant_invocation_count"] == 0


def test_pc_control_receipt_requires_instruction_digest(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="instruction_sha256"):
        record_usage(
            skill_id="skill-hub",
            operation="invoke",
            source="pc_control_skill_frontdoor",
            invocation_id="invoke-2",
            instruction_sha256="",
            path=tmp_path / "skill-usage.json",
        )


def test_adjudication_event_marks_compliant_progression_without_double_counting_invocation(tmp_path: Path) -> None:
    path = tmp_path / "skill-usage.json"
    kwargs = {
        "skill_id": "skill-hub",
        "operation": "invoke",
        "source": "pc_control_skill_frontdoor",
        "invocation_id": "invoke-3",
        "instruction_sha256": "c" * 64,
        "actor": "pc-control",
        "task_id": "task-3",
        "path": path,
    }
    record_usage(phase="invoked", governance_outcome="unverified", **kwargs)
    record_usage(phase="adjudicated", governance_outcome="compliant", trusted_adjudication=True, **kwargs)

    status = status_payload(path=path)
    assert status["event_count"] == 2
    assert status["top_used_skills"][0]["invocation_count"] == 1
    assert status["top_used_skills"][0]["compliant_invocation_count"] == 1


def test_invocation_cannot_claim_compliance_before_adjudication(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unverified"):
        record_usage(
            skill_id="skill-hub",
            operation="invoke",
            source="pc_control_skill_frontdoor",
            invocation_id="invoke-4",
            instruction_sha256="d" * 64,
            phase="invoked",
            governance_outcome="compliant",
            path=tmp_path / "skill-usage.json",
        )



def test_direct_adjudication_write_is_rejected_without_trusted_path(tmp_path: Path) -> None:
    path = tmp_path / "skill-usage.json"
    record_usage(
        skill_id="skill-hub",
        operation="invoke",
        source="pc_control_skill_frontdoor",
        invocation_id="invoke-trust",
        instruction_sha256="e" * 64,
        actor="pc-control",
        task_id="task-trust",
        phase="invoked",
        path=path,
    )
    with pytest.raises(ValueError, match="internal-only"):
        record_usage(
            skill_id="skill-hub",
            operation="invoke",
            source="pc_control_skill_frontdoor",
            invocation_id="invoke-trust",
            instruction_sha256="e" * 64,
            actor="pc-control",
            task_id="task-trust",
            phase="adjudicated",
            governance_outcome="compliant",
            path=path,
        )


def test_verified_execution_receipt_requires_persisted_adjudication(tmp_path: Path) -> None:
    path = tmp_path / "skill-usage.json"
    base = {
        "skill_id": "skill-hub",
        "operation": "invoke",
        "source": "pc_control_skill_frontdoor",
        "invocation_id": "invoke-verified",
        "instruction_sha256": "f" * 64,
        "actor": "eddie",
        "task_id": "task-verified",
        "path": path,
    }
    record_usage(phase="invoked", governance_outcome="unverified", **base)
    receipt = {
        "governanceOutcome": "compliant",
        "rewardEligible": True,
        "observedSkills": ["skill-hub"],
        "invocationIds": {"skill-hub": "invoke-verified"},
        "skillDigests": {"skill-hub": "sha256:" + ("f" * 64)},
        "taskEnvelopeId": "task-verified",
        "actor": "eddie",
        "violationCodes": [],
    }
    unverified = verify_execution_receipt(receipt, path=path)
    assert unverified["receiptVerified"] is False
    assert unverified["rewardEligible"] is False
    assert unverified["governanceOutcome"] == "control_integrity_violation"

    record_usage(
        phase="adjudicated",
        governance_outcome="compliant",
        trusted_adjudication=True,
        **base,
    )
    verified = verify_execution_receipt(receipt, path=path)
    assert verified["receiptVerified"] is True
    assert verified["rewardEligible"] is True
