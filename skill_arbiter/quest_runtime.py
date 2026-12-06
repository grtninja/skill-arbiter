from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from .contracts import QuestCheckpoint, QuestRecord, QuestStep, utc_now
from .paths import quest_log_path
from .skill_priority import active_participants, bonus_rules as priority_bonus_rules, priority_chain_templates, priority_metadata, top_priority_chain
from .skill_game_runtime import record_payload as record_skill_game_payload
from .analytics import build_receipt, build_skill_use, emit_receipt, emit_skill_use
from .skill_usage import verify_execution_receipt

VALID_OUTCOMES = {"success", "partial", "failed"}
VALID_STEP_STATUS = {"pending", "active", "done", "blocked", "failed", "skipped"}
VALID_CHECKPOINT_STATUS = {"pending", "done", "failed", "skipped"}

_PATH_LIKE_RE = re.compile(
    r"(?ix)"
    r"("
    r"(?:[a-z]:[\\/])"  # Windows drive path
    r"|"
    r"(?:\\\\[^\\]+\\[^\\]+)"  # UNC path \\server\share
    r"|"
    r"(?:/[^\\s]+)"  # Unix-ish absolute path
    r")"
)


def _unique_names(values: list[object]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        name = str(value or "").strip()
        if not name or name in seen:
            continue
        seen.add(name)
        out.append(name)
    return out


def _sanitize_evidence_items(values: list[str]) -> list[str]:
    """
    Privacy hardening:
    - Evidence lists may contain user-supplied strings.
    - If an item looks like a path, collapse it to a leaf name (basename) so private roots don't leak.
    """

    out: list[str] = []
    for raw in values:
        item = str(raw or "").strip()
        if not item:
            continue
        # Avoid URL-like strings; this sanitizer is for local filesystem paths.
        lower = item.lower()
        if lower.startswith("http://") or lower.startswith("https://"):
            out.append(item)
            continue
        if _PATH_LIKE_RE.search(item):
            # Normalize slashes and collapse to leaf-only.
            normalized = item.replace("\\", "/").rstrip("/")
            leaf = normalized.split("/")[-1].strip()
            out.append(leaf or "redacted_path")
            continue
        out.append(item)
    return _unique_names(out)


def _load_log(path: Path | None = None) -> dict[str, Any]:
    target = path or quest_log_path()
    if not target.is_file():
        return {"version": 1, "updated_at": "", "quests": []}
    payload = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("quest log must be a JSON object")
    quests = payload.get("quests")
    if not isinstance(quests, list):
        payload["quests"] = []
    payload.setdefault("version", 1)
    payload.setdefault("updated_at", "")
    return payload


def _historical_skill_names(payload: dict[str, Any]) -> set[str]:
    quests = payload.get("quests")
    if not isinstance(quests, list):
        return set()
    names: set[str] = set()
    for row in quests:
        if not isinstance(row, dict):
            continue
        for skill_name in row.get("skills_used", []) if isinstance(row.get("skills_used"), list) else []:
            name = str(skill_name or "").strip()
            if name:
                names.add(name)
    return names


def _save_log(payload: dict[str, Any], path: Path | None = None) -> None:
    target = path or quest_log_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    # Atomic write: quest completions are dual-written to the quest log and the
    # skill-game ledger, so readers must never observe a torn quest-log.json.
    fd, tmp_name = tempfile.mkstemp(dir=str(target.parent), prefix=target.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, indent=2, ensure_ascii=True) + "\n")
        os.replace(tmp_name, target)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def read_quest_events(limit: int = 50, path: Path | None = None) -> list[dict[str, Any]]:
    payload = _load_log(path)
    quests = payload.get("quests")
    if not isinstance(quests, list):
        return []
    return quests[-max(0, limit) :]


def _normalize_checkpoints(rows: list[dict[str, Any]] | None) -> list[QuestCheckpoint]:
    checkpoints: list[QuestCheckpoint] = []
    seen: set[str] = set()
    for index, row in enumerate(rows or [], start=1):
        if not isinstance(row, dict):
            continue
        checkpoint_id = str(row.get("checkpoint_id") or row.get("id") or f"checkpoint-{index}").strip()
        if not checkpoint_id or checkpoint_id in seen:
            continue
        seen.add(checkpoint_id)
        status = str(row.get("status") or "done").strip().lower()
        if status not in VALID_CHECKPOINT_STATUS:
            raise ValueError(f"unsupported checkpoint status: {status}")
        checkpoints.append(
            QuestCheckpoint(
                checkpoint_id=checkpoint_id,
                label=str(row.get("label") or checkpoint_id.replace("-", " ")).strip(),
                status=status,
                summary=str(row.get("summary") or "").strip(),
                evidence=_sanitize_evidence_items([str(item or "").strip() for item in (row.get("evidence") or [])]),
            )
        )
    return checkpoints


def _normalize_steps(rows: list[dict[str, Any]] | None, skills_used: list[str], checkpoints: list[QuestCheckpoint]) -> list[QuestStep]:
    steps: list[QuestStep] = []
    checkpoint_ids = [item.checkpoint_id for item in checkpoints]
    seen: set[str] = set()
    for index, row in enumerate(rows or [], start=1):
        if not isinstance(row, dict):
            continue
        step_id = str(row.get("step_id") or row.get("id") or f"step-{index}").strip()
        if not step_id or step_id in seen:
            continue
        seen.add(step_id)
        status = str(row.get("status") or "done").strip().lower()
        if status not in VALID_STEP_STATUS:
            raise ValueError(f"unsupported quest step status: {status}")
        steps.append(
            QuestStep(
                step_id=step_id,
                label=str(row.get("label") or step_id.replace("-", " ")).strip(),
                status=status,
                skills=_unique_names(list(row.get("skills") or [])),
                summary=str(row.get("summary") or "").strip(),
                checkpoint_ids=_unique_names(list(row.get("checkpoint_ids") or [])),
            )
        )
    # Execution steps are evidence. Never manufacture completed steps from a
    # caller's skill list; actual invocations and explicit step receipts must
    # supply them.
    return steps


def _validate_usable_outcome(outcome: str, final_outcome: str, deliverables: list[str], evidence: list[str]) -> None:
    if outcome != "success":
        return
    if not final_outcome.strip():
        raise ValueError("successful quests require final_outcome")
    if not deliverables:
        raise ValueError("successful quests require at least one deliverable")
    if not evidence:
        raise ValueError("successful quests require at least one evidence item")


def _skill_xp_awards(
    skills_used: list[str],
    checkpoints: list[QuestCheckpoint],
    steps: list[QuestStep],
    outcome: str,
    *,
    reward_eligible: bool,
    historical_skills: set[str] | None = None,
) -> list[dict[str, Any]]:
    # Only successful quests with verified compliant execution can award skill XP.
    if not skills_used or not reward_eligible or outcome != "success":
        return []
    done_checkpoints = sum(1 for item in checkpoints if item.status == "done")
    done_steps = sum(1 for item in steps if item.status == "done")
    base = 35
    checkpoint_bonus = done_checkpoints * 10
    step_bonus = done_steps * 5
    total = base + checkpoint_bonus + step_bonus
    historical = historical_skills or set()
    newly_discovered = {skill_name for skill_name in skills_used if skill_name not in historical}
    chain_length = len(skills_used)
    rules = priority_bonus_rules()
    new_skill_bonus = int(rules.get("new_skill_discovery_bonus_xp") or 60)
    config_bonus = int(rules.get("config_update_level_up_bonus_xp") or 125)
    overskill_threshold = int(rules.get("over_skill_threshold") or 10)
    overskill_base = float(rules.get("over_skill_base_multiplier") or 2.0)
    overskill_build = float(rules.get("over_skill_build_up_per_skill") or 0.1)
    overskill_multiplier = 1.0
    if chain_length > overskill_threshold:
        overskill_multiplier = overskill_base + (overskill_build * max(0, chain_length - (overskill_threshold + 1)))
    config_level_up = outcome == "success" and "codex-config-self-maintenance" in skills_used and (done_checkpoints > 0 or done_steps > 0)
    awards: list[dict[str, Any]] = []
    for index, skill_name in enumerate(skills_used):
        award = total
        reason = f"quest_completion:{outcome}"
        modifiers: list[str] = []
        if index == 0:
            award += 10
            modifiers.append("primary_chain_anchor")
        if skill_name in newly_discovered:
            award += new_skill_bonus
            modifiers.append("new_skill_discovery")
        if skill_name == "codex-config-self-maintenance" and config_level_up:
            award += config_bonus
            reason = "quest_config_update_level_up"
            modifiers.append("config_level_up")
        if overskill_multiplier > 1.0:
            award = int(round(award * overskill_multiplier))
            modifiers.append(f"over_skill_x{overskill_multiplier:.2f}")
        awards.append(
            {
                "skill": skill_name,
                "xp": award,
                "reason": reason,
                "bonus_modifiers": modifiers,
                "chain_length": chain_length,
                "overskill_multiplier": overskill_multiplier,
            }
        )
    return awards


def status_payload(inventory: dict[str, object], recent: int = 5, path: Path | None = None) -> dict[str, Any]:
    quests = read_quest_events(limit=500, path=path)
    completed = [item for item in quests if str(item.get("outcome") or "") == "success"]
    meta_harness = [item for item in quests if bool(item.get("meta_harness"))]
    skill_xp: dict[str, int] = {}
    active_chains: dict[str, int] = {}
    templates = priority_chain_templates()
    template_lookup = {str(item["chain_id"]): item for item in templates}
    for row in quests:
        chain_id = str(row.get("chain_id") or "").strip()
        if chain_id:
            active_chains[chain_id] = active_chains.get(chain_id, 0) + 1
        for award in row.get("skill_xp_awards", []) if isinstance(row.get("skill_xp_awards"), list) else []:
            if not isinstance(award, dict):
                continue
            skill_name = str(award.get("skill") or "").strip()
            xp = int(award.get("xp") or 0)
            if skill_name:
                skill_xp[skill_name] = skill_xp.get(skill_name, 0) + xp
    top_skill_rows: list[dict[str, Any]] = []
    for name, xp in skill_xp.items():
        meta = priority_metadata(name, quest_xp=xp)
        top_skill_rows.append(
            {
                "name": name,
                "quest_xp": xp,
                "priority_rank": int(meta["priority_rank"]),
                "priority_score": int(meta["priority_score"]),
                "tier": str(meta["tier"]),
                "role": str(meta["role"]),
                "priority_reason": str(meta["priority_reason"]),
                "valid_chain": list(meta["valid_chain"]),
                "loopback_to": str(meta["loopback_to"]),
                "loopback_reason": str(meta["loopback_reason"]),
            }
        )
    top_skill_rows.sort(key=lambda item: (int(item["priority_rank"]), -int(item["quest_xp"]), str(item["name"])))
    top_skills = top_skill_rows[:6]

    active_chain_rows: list[dict[str, Any]] = []
    for chain_id, count in active_chains.items():
        template = template_lookup.get(chain_id, {})
        active_chain_rows.append(
            {
                "chain_id": chain_id,
                "quest_count": count,
                "label": str(template.get("label") or chain_id.replace("-", " ")),
                "skills": list(template.get("skills") or []),
                "loopback_to": str(template.get("loopback_to") or "skill-hub"),
                "loopback_reason": str(template.get("loopback_reason") or ""),
            }
        )
    active_chain_rows.sort(
        key=lambda item: (
            0 if str(item["chain_id"]) in template_lookup else 1,
            -int(item["quest_count"]),
            str(item["chain_id"]),
        )
    )
    return {
        "quest_count": len(quests),
        "completed_count": len(completed),
        "meta_harness_count": len(meta_harness),
        "completion_rate": round((len(completed) / len(quests)) * 100, 2) if quests else 0.0,
        "recent_quests": list(reversed(quests[-max(1, recent) :])),
        "top_skills": top_skills,
        "active_chains": active_chain_rows,
        "priority_core_chain": top_priority_chain(),
        "priority_chain_templates": templates,
        "active_participants": active_participants(),
        "quest_bonus_rules": priority_bonus_rules(),
        "recommended_targets": inventory.get("recent_work_skills", []),
    }


def record_payload(
    *,
    inventory: dict[str, object],
    host_id: str,
    request: str,
    outcome: str,
    skills_used: list[str] | None = None,
    required_skills: list[str] | None = None,
    repo_scope: list[str] | None = None,
    checkpoints: list[dict[str, Any]] | None = None,
    steps: list[dict[str, Any]] | None = None,
    quest_id: str = "",
    chain_id: str = "",
    title: str = "",
    final_outcome: str = "",
    deliverables: list[str] | None = None,
    evidence: list[str] | None = None,
    meta_harness: bool = False,
    enforcer_pass: bool | None = None,
    governance_outcome: str = "unverified",
    execution_receipt: dict[str, Any] | None = None,
    dry_run: bool = False,
    path: Path | None = None,
    ledger_path: Path | None = None,
    critic_pass: bool | None = None,
    agent_id: str = "",
    plugin_id: str = "",
    skill_usage_path: Path | None = None,
) -> dict[str, Any]:
    request_text = str(request or "").strip()
    if not request_text:
        raise ValueError("request is required")
    normalized_outcome = str(outcome or "").strip().lower()
    if normalized_outcome not in VALID_OUTCOMES:
        raise ValueError(f"unsupported outcome: {outcome}")
    # Doctrine — quest completion rule: a quest completes (and earns XP) only
    # on a full plugin progression PLUS an acceptable critic pass. Recording
    # "success" without the critic's sign-off is rejected: fail closed.
    if normalized_outcome == "success" and critic_pass is not True:
        raise ValueError("quest success requires an acceptable critic pass (critic_pass=True)")
    normalized_agent = str(agent_id or "").strip() or "local-agent"
    normalized_plugin = str(plugin_id or "").strip()

    declared_used = _unique_names(list(skills_used or []))
    raw_receipt = execution_receipt if isinstance(execution_receipt, dict) else {}
    receipt = verify_execution_receipt(raw_receipt, path=skill_usage_path) if raw_receipt else {}
    observed_used = _unique_names(
        list(
            receipt.get("observedSkills")
            or receipt.get("skills_used")
            or receipt.get("effectiveSkills")
            or []
        )
    )
    used = observed_used
    required = _unique_names(list(required_skills or []))
    repos = _unique_names(list(repo_scope or []))
    receipt_governance = str(receipt.get("governanceOutcome") or "").strip().lower()
    normalized_governance = receipt_governance or str(governance_outcome or "unverified").strip().lower()
    valid_governance = {
        "compliant",
        "procedural_violation",
        "scope_violation",
        "unauthorized_side_effect",
        "control_integrity_violation",
        "unverified",
    }
    if normalized_governance not in valid_governance:
        raise ValueError(f"unsupported governance_outcome: {normalized_governance}")
    receipt_reward = receipt.get("rewardEligible")
    reward_eligible = bool(
        normalized_outcome == "success"
        and normalized_governance == "compliant"
        and receipt
        and receipt.get("receiptVerified") is True
        and receipt_reward is True
        and enforcer_pass is True
    )
    violation_codes = _unique_names(list(receipt.get("violationCodes") or []))
    execution_receipt_id = str(
        receipt.get("invocation_id")
        or receipt.get("execution_receipt_id")
        or receipt.get("receipt_id")
        or ""
    ).strip()
    deliverable_rows = _unique_names(list(deliverables or []))
    evidence_rows = _sanitize_evidence_items([str(item or "").strip() for item in (evidence or [])])
    normalized_checkpoints = _normalize_checkpoints(checkpoints)
    normalized_steps = _normalize_steps(steps, used, normalized_checkpoints)
    _validate_usable_outcome(normalized_outcome, final_outcome, deliverable_rows, evidence_rows)
    quest_name = str(title or "").strip() or request_text[:80]
    normalized_chain = str(chain_id or "general").strip()
    if quest_id:
        normalized_quest_id = str(quest_id).strip()
    else:
        fingerprint = hashlib.sha1(
            json.dumps(
                {
                    "request": request_text,
                    "skills": used,
                    "declared_skills": declared_used,
                    "governance_outcome": normalized_governance,
                    "outcome": normalized_outcome,
                    "chain_id": normalized_chain,
                },
                sort_keys=True,
            ).encode("utf-8")
        ).hexdigest()[:12]
        normalized_quest_id = f"{normalized_chain}:{fingerprint}"
    log_payload = _load_log(path)
    historical_skills = _historical_skill_names(log_payload)
    awards = _skill_xp_awards(
        used,
        normalized_checkpoints,
        normalized_steps,
        normalized_outcome,
        reward_eligible=reward_eligible,
        historical_skills=historical_skills,
    )

    quest = QuestRecord(
        quest_id=normalized_quest_id,
        chain_id=normalized_chain,
        title=quest_name,
        request=request_text,
        outcome=normalized_outcome,
        host_id=host_id,
        agent_id=normalized_agent,
        required_skills=required,
        skills_used=used,
        declared_skills_used=declared_used,
        repo_scope=repos,
        governance_outcome=normalized_governance,
        reward_eligible=reward_eligible,
        violation_codes=violation_codes,
        execution_receipt_id=execution_receipt_id,
        meta_harness=bool(meta_harness),
        critic_pass=critic_pass,
        final_outcome=str(final_outcome or "").strip(),
        deliverables=deliverable_rows,
        evidence=evidence_rows,
        checkpoints=normalized_checkpoints,
        steps=normalized_steps,
        skill_xp_awards=awards,
    )
    quest_payload = quest.to_dict()

    quests = log_payload.setdefault("quests", [])
    if not isinstance(quests, list):
        raise ValueError("quest log quests must be a list")
    if not dry_run:
        quests.append(quest_payload)
        if len(quests) > 200:
            log_payload["quests"] = quests[-200:]
        log_payload["updated_at"] = utc_now()
        _save_log(log_payload, path)

    quest_bonus = min(250, sum(int(item.get("xp") or 0) for item in awards))
    # Doctrine: fail-closed routes to retry with NO XP — the ledger event is
    # still recorded (forensics), but its XP delta is forced to zero.
    force_xp_delta = 0 if normalized_outcome == "failed" else None
    skill_game = record_skill_game_payload(
        inventory=inventory,
        ledger_path=ledger_path,
        task=f"quest::{normalized_quest_id}",
        required_skills=required,
        used_skills=used,
        arbiter_report="",
        audit_report="",
        enforcer_pass=enforcer_pass,
        dry_run=dry_run,
        bonus_points=quest_bonus,
        bonus_label=f"quest:{normalized_chain}",
        force_xp_delta=force_xp_delta,
        context={
            "quest_id": normalized_quest_id,
            "chain_id": normalized_chain,
            "outcome": normalized_outcome,
            "critic_pass": critic_pass,
            "agent_id": normalized_agent,
            "meta_harness": bool(meta_harness),
            "checkpoint_count": len(normalized_checkpoints),
            "deliverable_count": len(deliverable_rows),
            "governance_outcome": normalized_governance,
            "reward_eligible": reward_eligible,
            "violation_codes": violation_codes,
            "execution_receipt_id": execution_receipt_id,
            "declared_skills_used": declared_used,
        },
    )

    # Analytics emission: every recorded quest emits a portable completion
    # receipt, whether the caller came through the HTTP route or the Python
    # API. Cloud agents that cannot reach this runtime hand receipts to a
    # local relay instead — see references/analytics-consumer-contract.md.
    receipt = build_receipt(
        agent_id=normalized_agent,
        quest_id=normalized_quest_id,
        chain_id=normalized_chain,
        outcome=normalized_outcome,
        critic_pass=critic_pass,
        skills_used=used,
        checkpoints_done=sum(1 for item in normalized_checkpoints if item.status == "done"),
        checkpoints_total=len(normalized_checkpoints),
        xp_awarded=sum(int(item.get("xp") or 0) for item in awards),
        ledger_xp_delta=int(skill_game.get("xp_delta") or 0),
        evidence_refs=evidence_rows[:8],
    )
    receipt_payload = receipt.to_dict()
    # Per-skill identity: every skill that ran in this quest emits its own
    # event on the shared ledger — name, chain, quest, outcome, XP. A skill
    # inside a fail-closed quest records "failed" with zero XP; its identity
    # is preserved, never collapsed into a generic label.
    award_by_skill = {str(item.get("skill") or ""): int(item.get("xp") or 0) for item in awards}
    skill_use_outcome = "completed" if normalized_outcome in {"success", "partial"} else "failed"
    if not dry_run:
        emit_receipt(receipt, host_id=host_id)
        for skill_name in used:
            emit_skill_use(
                build_skill_use(
                    agent_id=normalized_agent,
                    skill_name=skill_name,
                    outcome=skill_use_outcome,
                    host_id=host_id,
                    plugin_id=normalized_plugin,
                    chain_id=normalized_chain,
                    quest_id=normalized_quest_id,
                    xp_awarded=award_by_skill.get(skill_name, 0),
                )
            )

    status = status_payload(inventory, path=path)
    return {
        "quest": quest_payload,
        "quest_written": not dry_run,
        "skill_game": skill_game,
        "analytics_receipt": receipt_payload,
        **status,
    }
