from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


@dataclass
class SkillRecord:
    name: str
    source_type: str
    origin: str
    description: str
    author: str
    canonical_source: str
    local_presence: str
    version_or_commit: str
    drift_state: str
    risk_class: str
    recommended_action: str
    host_id: str
    ownership: str = ""
    legitimacy_status: str = ""
    legitimacy_reason: str = ""
    review_fingerprint: str = ""
    notes: list[str] = field(default_factory=list)
    finding_codes: list[str] = field(default_factory=list)
    finding_details: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SourceRecord:
    source_id: str
    source_type: str
    origin: str
    version_or_commit: str
    local_presence: str
    drift_state: str
    risk_class: str
    recommended_action: str
    host_id: str
    remote_url: str = ""
    compatibility_surface: str = ""
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class IncidentRecord:
    incident_id: str
    category: str
    severity: str
    subject: str
    summary: str
    host_id: str
    requires_confirmation: bool
    ownership: str = ""
    legitimacy_status: str = ""
    evidence_codes: list[str] = field(default_factory=list)
    finding_details: list[dict[str, str]] = field(default_factory=list)
    recommended_steps: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PolicyDecision:
    subject: str
    action: str
    reason: str
    severity: str
    requires_confirmation: bool
    host_id: str
    evidence_codes: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PrivacyFinding:
    path: str
    line: int
    col: int
    kind: str
    snippet: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SelfGovernanceFinding:
    severity: str
    code: str
    message: str
    path: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AuditEvent:
    event_type: str
    subject: str
    detail: str
    host_id: str
    requires_confirmation: bool = False
    evidence_codes: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CollaborationEvent:
    event_id: str
    task: str
    outcome: str
    host_id: str
    collaborators: list[str] = field(default_factory=list)
    repo_scope: list[str] = field(default_factory=list)
    skills_used: list[str] = field(default_factory=list)
    proposed_skill_work: list[dict[str, str]] = field(default_factory=list)
    note: str = ""
    stability: str = "emerging"
    created_at: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class QuestCheckpoint:
    checkpoint_id: str
    label: str
    status: str
    summary: str = ""
    evidence: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class QuestStep:
    step_id: str
    label: str
    status: str
    skills: list[str] = field(default_factory=list)
    summary: str = ""
    checkpoint_ids: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class QuestRecord:
    quest_id: str
    chain_id: str
    title: str
    request: str
    outcome: str
    host_id: str
    agent_id: str = ""
    required_skills: list[str] = field(default_factory=list)
    skills_used: list[str] = field(default_factory=list)
    declared_skills_used: list[str] = field(default_factory=list)
    repo_scope: list[str] = field(default_factory=list)
    governance_outcome: str = "unverified"
    reward_eligible: bool = False
    violation_codes: list[str] = field(default_factory=list)
    execution_receipt_id: str = ""
    meta_harness: bool = False
    critic_pass: bool | None = None
    final_outcome: str = ""
    deliverables: list[str] = field(default_factory=list)
    evidence: list[str] = field(default_factory=list)
    checkpoints: list[QuestCheckpoint] = field(default_factory=list)
    steps: list[QuestStep] = field(default_factory=list)
    skill_xp_awards: list[dict[str, Any]] = field(default_factory=list)
    created_at: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["checkpoints"] = [item.to_dict() for item in self.checkpoints]
        payload["steps"] = [item.to_dict() for item in self.steps]
        return payload


ANALYTICS_RECEIPT_SCHEMA = "starframe.analytics_receipt.v1"
SKILL_USE_EVENT_SCHEMA = "starframe.skill_use_event.v1"

VALID_SKILL_USE_OUTCOMES = {"started", "completed", "failed"}


@dataclass
class SkillUseEvent:
    """One skill execution, with identity preserved.

    This is the shared skill/plugin event taxonomy every agent writes and
    every surface reads. A skill run is identified by (agent_id, skill_name,
    plugin_id, chain_id, quest_id) — never collapsed into a generic label
    like "Computer Use". Outcome is per-skill: a skill that ran inside a
    fail-closed quest records ``failed`` with zero XP rather than vanishing.
    """

    event_id: str
    agent_id: str
    host_id: str
    skill_name: str
    outcome: str
    plugin_id: str = ""
    chain_id: str = ""
    quest_id: str = ""
    xp_awarded: int = 0
    duration_ms: int = 0
    schema: str = SKILL_USE_EVENT_SCHEMA
    issued_at: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "SkillUseEvent":
        if not isinstance(payload, dict):
            raise ValueError("skill use event must be a JSON object")
        if str(payload.get("schema") or "") != SKILL_USE_EVENT_SCHEMA:
            raise ValueError(f"unsupported skill use event schema: {payload.get('schema')!r}")
        agent_id = str(payload.get("agent_id") or "").strip()
        skill_name = str(payload.get("skill_name") or "").strip()
        if not agent_id:
            raise ValueError("skill use event requires agent_id")
        if not skill_name:
            raise ValueError("skill use event requires skill_name")
        outcome = str(payload.get("outcome") or "").strip().lower()
        if outcome not in VALID_SKILL_USE_OUTCOMES:
            raise ValueError(f"unsupported skill use outcome: {payload.get('outcome')!r}")
        return cls(
            event_id=str(payload.get("event_id") or "").strip(),
            agent_id=agent_id,
            host_id=str(payload.get("host_id") or "").strip(),
            skill_name=skill_name,
            outcome=outcome,
            plugin_id=str(payload.get("plugin_id") or "").strip(),
            chain_id=str(payload.get("chain_id") or "").strip(),
            quest_id=str(payload.get("quest_id") or "").strip(),
            xp_awarded=int(payload.get("xp_awarded") or 0),
            duration_ms=max(0, int(payload.get("duration_ms") or 0)),
            issued_at=str(payload.get("issued_at") or "").strip(),
        )


@dataclass
class AnalyticsReceipt:
    """Portable completion receipt.

    Any agent — local or cloud — can emit one. It is the unit of skill-game
    analytics: the UI consumes receipts (via the ledger/audit surfaces), and
    cloud agents that cannot reach the loopback runtime hand receipts to a
    local relay (e.g. via the PR thread) for ingestion.
    """

    receipt_id: str
    agent_id: str
    quest_id: str
    chain_id: str
    outcome: str
    critic_pass: bool | None
    skills_used: list[str] = field(default_factory=list)
    checkpoints_done: int = 0
    checkpoints_total: int = 0
    xp_awarded: int = 0
    ledger_xp_delta: int = 0
    evidence_refs: list[str] = field(default_factory=list)
    schema: str = ANALYTICS_RECEIPT_SCHEMA
    issued_at: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "AnalyticsReceipt":
        if not isinstance(payload, dict):
            raise ValueError("analytics receipt must be a JSON object")
        if str(payload.get("schema") or "") != ANALYTICS_RECEIPT_SCHEMA:
            raise ValueError(f"unsupported analytics receipt schema: {payload.get('schema')!r}")
        agent_id = str(payload.get("agent_id") or "").strip()
        quest_id = str(payload.get("quest_id") or "").strip()
        if not agent_id:
            raise ValueError("analytics receipt requires agent_id")
        if not quest_id:
            raise ValueError("analytics receipt requires quest_id")
        outcome = str(payload.get("outcome") or "").strip().lower()
        if outcome not in {"success", "partial", "failed"}:
            raise ValueError(f"unsupported receipt outcome: {payload.get('outcome')!r}")
        critic_raw = payload.get("critic_pass")
        critic_pass = None if critic_raw is None else bool(critic_raw)
        return cls(
            receipt_id=str(payload.get("receipt_id") or "").strip(),
            agent_id=agent_id,
            quest_id=quest_id,
            chain_id=str(payload.get("chain_id") or "").strip(),
            outcome=outcome,
            critic_pass=critic_pass,
            skills_used=[str(item).strip() for item in (payload.get("skills_used") or []) if str(item).strip()],
            checkpoints_done=int(payload.get("checkpoints_done") or 0),
            checkpoints_total=int(payload.get("checkpoints_total") or 0),
            xp_awarded=int(payload.get("xp_awarded") or 0),
            ledger_xp_delta=int(payload.get("ledger_xp_delta") or 0),
            evidence_refs=[str(item).strip() for item in (payload.get("evidence_refs") or []) if str(item).strip()],
            issued_at=str(payload.get("issued_at") or "").strip(),
        )


@dataclass
class MitigationStep:
    step_id: str
    label: str
    status: str
    summary: str
    requires_confirmation: bool = False
    auto_allowed: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class MitigationCase:
    case_id: str
    subject: str
    classification: str
    severity: str
    source_domain: str
    hostile: bool
    rebuildable: bool
    summary: str
    operator_summary: str = ""
    recommended_path: str = ""
    finding_codes: list[str] = field(default_factory=list)
    evidence_codes: list[str] = field(default_factory=list)
    finding_details: list[dict[str, str]] = field(default_factory=list)
    next_actions: list[str] = field(default_factory=list)
    steps: list[MitigationStep] = field(default_factory=list)
    created_at: str = field(default_factory=utc_now)
    updated_at: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["steps"] = [step.to_dict() for step in self.steps]
        return payload
