"""Persist synthetic invocation/adjudication evidence for hermetic reward tests."""
from __future__ import annotations

from pathlib import Path
from skill_arbiter.skill_usage import record_usage


def verified_receipt(
    path: Path,
    skills: list[str],
    *,
    task_id: str,
    actor: str = "host-test",
    governance_outcome: str = "compliant",
    violation_codes: list[str] | None = None,
) -> dict[str, object]:
    invocation_ids: dict[str, str] = {}
    skill_digests: dict[str, str] = {}
    for index, skill in enumerate(skills):
        invocation_id = f"{task_id}:{index}:{skill}"
        digest = ("%064x" % (index + 1))[-64:]
        invocation_ids[skill] = invocation_id
        skill_digests[skill] = "sha256:" + digest
        common = {
            "skill_id": skill,
            "operation": "invoke",
            "source": "pc_control_skill_frontdoor",
            "invocation_id": invocation_id,
            "instruction_sha256": digest,
            "actor": actor,
            "task_id": task_id,
            "path": path,
        }
        record_usage(phase="invoked", governance_outcome="unverified", **common)
        record_usage(
            phase="adjudicated",
            governance_outcome=governance_outcome,
            trusted_adjudication=True,
            **common,
        )
    return {
        "governanceOutcome": governance_outcome,
        "rewardEligible": governance_outcome == "compliant",
        "observedSkills": skills,
        "invocationIds": invocation_ids,
        "skillDigests": skill_digests,
        "taskEnvelopeId": task_id,
        "actor": actor,
        "violationCodes": list(violation_codes or []),
    }
