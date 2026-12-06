"""Skill-game analytics emission.

Every quest record and every skill-game score event emits a portable
:class:`AnalyticsReceipt`. Local agents emit directly; cloud agents that
cannot reach the loopback runtime (e.g. Codex via the PR connector) hand
receipts to a local relay for ingestion. The desktop UI consumes receipts
through the ledger/audit surfaces — see
``references/analytics-consumer-contract.md``.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from .audit_log import append_audit_event
from .contracts import (
    AnalyticsReceipt,
    AuditEvent,
    SKILL_USE_EVENT_SCHEMA,
    SkillUseEvent,
)
from .paths import analytics_ledger_path


def build_receipt(
    *,
    agent_id: str,
    quest_id: str,
    chain_id: str = "",
    outcome: str,
    critic_pass: bool | None = None,
    skills_used: list[str] | None = None,
    checkpoints_done: int = 0,
    checkpoints_total: int = 0,
    xp_awarded: int = 0,
    ledger_xp_delta: int = 0,
    evidence_refs: list[str] | None = None,
) -> AnalyticsReceipt:
    """Build (but do not yet deliver) an analytics receipt."""

    normalized_agent = str(agent_id or "").strip()
    if not normalized_agent:
        raise ValueError("analytics receipt requires agent_id")
    normalized_quest = str(quest_id or "").strip()
    if not normalized_quest:
        raise ValueError("analytics receipt requires quest_id")
    normalized_outcome = str(outcome or "").strip().lower()
    if normalized_outcome not in {"success", "partial", "failed"}:
        raise ValueError(f"unsupported receipt outcome: {outcome!r}")
    fingerprint = hashlib.sha1(
        json.dumps(
            {
                "agent": normalized_agent,
                "quest": normalized_quest,
                "chain": str(chain_id or "").strip(),
                "outcome": normalized_outcome,
                "critic_pass": critic_pass,
                "skills": [str(item).strip() for item in (skills_used or []) if str(item).strip()],
                "checkpoints": [max(0, int(checkpoints_done or 0)), max(0, int(checkpoints_total or 0))],
                "xp": [int(xp_awarded or 0), int(ledger_xp_delta or 0)],
                "evidence": [str(item).strip() for item in (evidence_refs or []) if str(item).strip()],
            },
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()[:12]
    return AnalyticsReceipt(
        receipt_id=f"receipt:{normalized_quest}:{fingerprint}",
        agent_id=normalized_agent,
        quest_id=normalized_quest,
        chain_id=str(chain_id or "").strip(),
        outcome=normalized_outcome,
        critic_pass=None if critic_pass is None else bool(critic_pass),
        skills_used=[str(item).strip() for item in (skills_used or []) if str(item).strip()],
        checkpoints_done=max(0, int(checkpoints_done or 0)),
        checkpoints_total=max(0, int(checkpoints_total or 0)),
        xp_awarded=int(xp_awarded or 0),
        ledger_xp_delta=int(ledger_xp_delta or 0),
        evidence_refs=[str(item).strip() for item in (evidence_refs or []) if str(item).strip()],
    )


def emit_receipt(receipt: AnalyticsReceipt, *, host_id: str = "") -> dict[str, Any]:
    """Deliver a receipt to the local analytics surfaces.

    Appends an ``analytics_receipt`` audit event (visible in the desktop UI's
    audit feed and via ``/v1/audit-log``). The ledger remains the
    XP-of-record; the receipt is the analytics-of-record.
    """

    append_audit_event(
        AuditEvent(
            event_type="analytics_receipt",
            subject=receipt.quest_id,
            detail=(
                f"agent={receipt.agent_id} chain={receipt.chain_id or 'general'} "
                f"outcome={receipt.outcome} critic_pass={receipt.critic_pass} "
                f"xp_awarded={receipt.xp_awarded} ledger_delta={receipt.ledger_xp_delta}"
            ),
            host_id=str(host_id or ""),
            evidence_codes=list(receipt.skills_used[:8]),
        )
    )
    return receipt.to_dict()


def validate_receipt_payload(payload: dict[str, Any]) -> AnalyticsReceipt:
    """Validate an externally supplied receipt (e.g. from a cloud agent relay)."""

    return AnalyticsReceipt.from_dict(payload)


def build_skill_use(
    *,
    agent_id: str,
    skill_name: str,
    outcome: str,
    host_id: str = "",
    plugin_id: str = "",
    chain_id: str = "",
    quest_id: str = "",
    xp_awarded: int = 0,
    duration_ms: int = 0,
) -> SkillUseEvent:
    """Build a skill-use event with identity preserved.

    ``skill_name`` is never collapsed into a generic label: the taxonomy
    carries the exact skill (and its plugin, chain, and quest) so every
    surface reports the same identity.
    """

    normalized_agent = str(agent_id or "").strip()
    normalized_skill = str(skill_name or "").strip()
    if not normalized_agent:
        raise ValueError("skill use event requires agent_id")
    if not normalized_skill:
        raise ValueError("skill use event requires skill_name")
    normalized_outcome = str(outcome or "").strip().lower()
    if normalized_outcome not in {"started", "completed", "failed"}:
        raise ValueError(f"unsupported skill use outcome: {outcome!r}")
    fingerprint = hashlib.sha1(
        json.dumps(
            {
                "agent": normalized_agent,
                "skill": normalized_skill,
                "quest": str(quest_id or "").strip(),
                "outcome": normalized_outcome,
                "plugin": str(plugin_id or "").strip(),
                "chain": str(chain_id or "").strip(),
                "host": str(host_id or "").strip(),
                "xp": int(xp_awarded or 0),
                "duration_ms": max(0, int(duration_ms or 0)),
            },
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()[:12]
    return SkillUseEvent(
        event_id=f"skilluse:{fingerprint}",
        agent_id=normalized_agent,
        host_id=str(host_id or "").strip(),
        skill_name=normalized_skill,
        outcome=normalized_outcome,
        plugin_id=str(plugin_id or "").strip(),
        chain_id=str(chain_id or "").strip(),
        quest_id=str(quest_id or "").strip(),
        xp_awarded=int(xp_awarded or 0),
        duration_ms=max(0, int(duration_ms or 0)),
    )


def _append_ledger_line(payload: dict[str, Any], path=None) -> None:
    from pathlib import Path as _Path

    target = _Path(path) if path else analytics_ledger_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def emit_skill_use(event: SkillUseEvent, *, ledger_path=None) -> dict[str, Any]:
    """Append a skill-use event to the shared analytics ledger.

    This is the write every agent performs and every surface reads. Cloud
    agents that cannot reach this machine hand the event dict to a local
    relay, which validates (``SkillUseEvent.from_dict``) and emits here.
    """

    payload = event.to_dict()
    _append_ledger_line(payload, ledger_path)
    return payload


def read_skill_use_events(limit: int = 5000, ledger_path=None) -> list[dict[str, Any]]:
    """Read raw skill-use events from the shared ledger (newest last).

    Duplicate ``event_id`` rows are collapsed (first occurrence wins) so a
    retried or replayed relay handoff cannot double-count runs or XP. Rows
    with an empty ``event_id`` are legacy-tolerated and pass through.
    """

    from pathlib import Path as _Path

    target = _Path(ledger_path) if ledger_path else analytics_ledger_path()
    if not target.is_file():
        return []
    rows: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for line in target.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict) and str(row.get("schema") or "") == SKILL_USE_EVENT_SCHEMA:
            event_id = str(row.get("event_id") or "").strip()
            if event_id:
                if event_id in seen_ids:
                    continue
                seen_ids.add(event_id)
            rows.append(row)
    return rows[-max(0, limit):] if limit else rows


def skill_usage_summary(ledger_path=None, limit: int = 5000) -> dict[str, Any]:
    """Canonical per-skill analytics: the one aggregation every surface reads.

    Returns, per skill: runs, completed, failed, total XP, distinct agents,
    plugin/chain attribution, and last use. ``coverage_from`` marks when
    this taxonomy started recording — earlier history lives in the legacy
    surfaces, not here, and must not be mixed into these counters.
    """

    events = read_skill_use_events(limit=limit, ledger_path=ledger_path)
    by_skill: dict[str, dict[str, Any]] = {}
    by_plugin: dict[str, int] = {}
    by_agent: dict[str, int] = {}
    for row in events:
        name = str(row.get("skill_name") or "").strip()
        if not name:
            continue
        entry = by_skill.setdefault(
            name,
            {
                "skill_name": name,
                "runs": 0,
                "completed": 0,
                "failed": 0,
                "total_xp": 0,
                "agents": set(),
                "plugin_ids": set(),
                "chain_ids": set(),
                "last_issued_at": "",
            },
        )
        entry["runs"] += 1
        outcome = str(row.get("outcome") or "")
        if outcome == "completed":
            entry["completed"] += 1
        elif outcome == "failed":
            entry["failed"] += 1
        entry["total_xp"] += int(row.get("xp_awarded") or 0)
        agent = str(row.get("agent_id") or "").strip()
        if agent:
            entry["agents"].add(agent)
            by_agent[agent] = by_agent.get(agent, 0) + 1
        plugin_id = str(row.get("plugin_id") or "").strip()
        if plugin_id:
            entry["plugin_ids"].add(plugin_id)
            by_plugin[plugin_id] = by_plugin.get(plugin_id, 0) + 1
        chain_id = str(row.get("chain_id") or "").strip()
        if chain_id:
            entry["chain_ids"].add(chain_id)
        issued = str(row.get("issued_at") or "")
        if issued > entry["last_issued_at"]:
            entry["last_issued_at"] = issued
    skills = []
    for entry in by_skill.values():
        skills.append(
            {
                "skill_name": entry["skill_name"],
                "runs": entry["runs"],
                "completed": entry["completed"],
                "failed": entry["failed"],
                "total_xp": entry["total_xp"],
                "agents": sorted(entry["agents"]),
                "plugin_ids": sorted(entry["plugin_ids"]),
                "chain_ids": sorted(entry["chain_ids"]),
                "last_issued_at": entry["last_issued_at"],
            }
        )
    skills.sort(key=lambda item: (-item["runs"], -item["total_xp"], item["skill_name"]))
    return {
        "schema": "starframe.skill_usage_summary.v1",
        "event_count": len(events),
        "skill_count": len(skills),
        "total_runs": sum(item["runs"] for item in skills),
        "coverage_from": events[0].get("issued_at", "") if events else "",
        "skills": skills,
        "by_plugin": dict(sorted(by_plugin.items(), key=lambda item: -item[1])),
        "by_agent": dict(sorted(by_agent.items(), key=lambda item: -item[1])),
    }
