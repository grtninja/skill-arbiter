from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any

from .paths import skill_usage_log_path


VALID_USAGE_PHASES = {"invoked", "adjudicated"}

VALID_GOVERNANCE_OUTCOMES = {
    "compliant",
    "procedural_violation",
    "scope_violation",
    "unauthorized_side_effect",
    "control_integrity_violation",
    "unverified",
}
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load(path: Path | None = None) -> dict[str, Any]:
    target = path or skill_usage_log_path()
    if not target.is_file():
        return {"version": 1, "updated_at": "", "events": []}
    payload = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("skill usage ledger must be a JSON object")
    events = payload.get("events")
    if not isinstance(events, list):
        payload["events"] = []
    payload.setdefault("version", 1)
    payload.setdefault("updated_at", "")
    return payload


def _save(payload: dict[str, Any], path: Path | None = None) -> None:
    target = path or skill_usage_log_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def read_usage_events(limit: int = 100, path: Path | None = None) -> list[dict[str, Any]]:
    payload = _load(path)
    events = payload.get("events")
    if not isinstance(events, list):
        return []
    return [row for row in events[-max(0, limit):] if isinstance(row, dict)]


def record_usage(
    *,
    skill_id: str,
    operation: str,
    source: str,
    invocation_id: str,
    instruction_sha256: str,
    actor: str = "",
    task_id: str = "",
    phase: str = "invoked",
    governance_outcome: str = "unverified",
    evidence: list[str] | None = None,
    dry_run: bool = False,
    trusted_adjudication: bool = False,
    path: Path | None = None,
) -> dict[str, Any]:
    skill = str(skill_id or "").strip()
    op = str(operation or "").strip()
    src = str(source or "").strip()
    invocation = str(invocation_id or "").strip()
    digest = str(instruction_sha256 or "").strip().lower()
    usage_phase = str(phase or "invoked").strip().lower()
    governance = str(governance_outcome or "unverified").strip().lower()
    if not skill:
        raise ValueError("skill_id is required")
    if not op:
        raise ValueError("operation is required")
    if not src:
        raise ValueError("source is required")
    if not invocation:
        raise ValueError("invocation_id is required")
    if usage_phase not in VALID_USAGE_PHASES:
        raise ValueError(f"unsupported skill usage phase: {phase}")
    if governance not in VALID_GOVERNANCE_OUTCOMES:
        raise ValueError(f"unsupported governance_outcome: {governance_outcome}")
    if usage_phase == "invoked" and governance != "unverified":
        raise ValueError("invocation phase must remain unverified until post-execution adjudication")
    if usage_phase == "adjudicated" and not trusted_adjudication:
        raise ValueError("adjudicated skill usage is internal-only and requires capability execution adjudication")
    if src == "pc_control_skill_frontdoor" and not _SHA256_RE.fullmatch(digest):
        raise ValueError("pc_control_skill_frontdoor receipts require instruction_sha256")

    payload = _load(path)
    events = payload.setdefault("events", [])
    if not isinstance(events, list):
        raise ValueError("skill usage ledger events must be a list")
    if usage_phase == "adjudicated":
        invoked = next(
            (
                row
                for row in reversed(events)
                if isinstance(row, dict)
                and str(row.get("invocation_id") or "") == invocation
                and str(row.get("skill_id") or "") == skill
                and str(row.get("phase") or "") == "invoked"
                and str(row.get("instruction_sha256") or "").lower() == digest
            ),
            None,
        )
        if invoked is None:
            raise ValueError("adjudication requires a matching recorded invocation receipt")
        if str(invoked.get("source") or "") != src:
            raise ValueError("adjudication source does not match the recorded invocation")
        if task_id and str(invoked.get("task_id") or "") != str(task_id).strip():
            raise ValueError("adjudication task_id does not match the recorded invocation")
        if actor and str(invoked.get("actor") or "") != str(actor).strip():
            raise ValueError("adjudication actor does not match the recorded invocation")
    for row in events:
        if (
            isinstance(row, dict)
            and str(row.get("invocation_id") or "") == invocation
            and str(row.get("phase") or "invoked") == usage_phase
        ):
            return {"event": row, "written": False, "duplicate": True}

    event = {
        "created_at": _now(),
        "invocation_id": invocation,
        "skill_id": skill,
        "operation": op,
        "source": src,
        "instruction_sha256": digest,
        "phase": usage_phase,
        "actor": str(actor or "").strip(),
        "task_id": str(task_id or "").strip(),
        "governance_outcome": governance,
        "reward_eligible": usage_phase == "adjudicated" and governance == "compliant",
        "evidence": [str(item).strip() for item in (evidence or []) if str(item).strip()][:32],
    }
    if not dry_run:
        events.append(event)
        if len(events) > 2000:
            payload["events"] = events[-2000:]
        payload["updated_at"] = event["created_at"]
        _save(payload, path)
    return {"event": event, "written": not dry_run, "duplicate": False}



def verify_execution_receipt(
    receipt: dict[str, Any],
    *,
    path: Path | None = None,
) -> dict[str, Any]:
    """Bind quest/reward input to persisted post-execution usage receipts."""

    if not isinstance(receipt, dict):
        raise ValueError("execution receipt must be an object")
    observed = [str(item).strip() for item in (receipt.get("observedSkills") or []) if str(item).strip()]
    invocation_ids = receipt.get("invocationIds") if isinstance(receipt.get("invocationIds"), dict) else {}
    skill_digests = receipt.get("skillDigests") if isinstance(receipt.get("skillDigests"), dict) else {}
    task_id = str(receipt.get("taskEnvelopeId") or receipt.get("task_id") or "").strip()
    actor = str(receipt.get("actor") or "").strip()
    governance = str(receipt.get("governanceOutcome") or "unverified").strip().lower()
    canonical = dict(receipt)
    canonical["receiptVerified"] = False
    canonical["rewardEligible"] = False
    if not observed:
        codes = [str(item) for item in (receipt.get("violationCodes") or []) if str(item)]
        if "no_observed_skill_invocations" not in codes:
            codes.append("no_observed_skill_invocations")
        canonical["violationCodes"] = codes
        return canonical

    events = read_usage_events(limit=2000, path=path)
    verification_failures: list[str] = []
    for skill in observed:
        invocation_id = str(invocation_ids.get(skill) or "").strip()
        digest = str(skill_digests.get(skill) or "").strip().lower()
        if digest.startswith("sha256:"):
            digest = digest.split(":", 1)[1]
        if not invocation_id or not _SHA256_RE.fullmatch(digest):
            verification_failures.append(f"usage_receipt_identity_missing:{skill}")
            continue
        match = next(
            (
                row
                for row in reversed(events)
                if isinstance(row, dict)
                and str(row.get("phase") or "") == "adjudicated"
                and str(row.get("skill_id") or "") == skill
                and str(row.get("invocation_id") or "") == invocation_id
                and str(row.get("instruction_sha256") or "").lower() == digest
                and str(row.get("task_id") or "") == task_id
                and str(row.get("actor") or "") == actor
                and str(row.get("governance_outcome") or "") == governance
            ),
            None,
        )
        if match is None:
            verification_failures.append(f"adjudicated_usage_receipt_missing:{skill}")

    codes = [str(item) for item in (receipt.get("violationCodes") or []) if str(item)]
    codes.extend(code for code in verification_failures if code not in codes)
    canonical["violationCodes"] = codes
    if verification_failures:
        if governance == "compliant":
            canonical["governanceOutcome"] = "control_integrity_violation"
        return canonical
    canonical["receiptVerified"] = True
    canonical["rewardEligible"] = governance == "compliant" and receipt.get("rewardEligible") is True
    return canonical

def status_payload(*, recent: int = 20, path: Path | None = None) -> dict[str, Any]:
    events = read_usage_events(limit=2000, path=path)
    counts: dict[str, int] = {}
    compliant_counts: dict[str, int] = {}
    for row in events:
        skill = str(row.get("skill_id") or "").strip()
        if not skill:
            continue
        phase = str(row.get("phase") or "invoked")
        if phase == "invoked":
            counts[skill] = counts.get(skill, 0) + 1
        if phase == "adjudicated" and str(row.get("governance_outcome") or "") == "compliant":
            compliant_counts[skill] = compliant_counts.get(skill, 0) + 1
    ranked = [
        {
            "skill_id": skill,
            "invocation_count": count,
            "compliant_invocation_count": compliant_counts.get(skill, 0),
        }
        for skill, count in counts.items()
    ]
    ranked.sort(key=lambda row: (-int(row["invocation_count"]), str(row["skill_id"])))
    return {
        "event_count": len(events),
        "used_skill_count": len(counts),
        "top_used_skills": ranked[:24],
        "recent_invocations": list(reversed(events[-max(1, recent):])),
    }
