from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from .paths import REPO_ROOT


CONTRACT_PATH = REPO_ROOT / "references" / "skill-priority-chain-contract.json"
PRIVATE_CHAIN_OVERLAY_PATH = REPO_ROOT / "skill_arbiter" / "private" / "skill-priority-chain-overlay.json"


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


def _load_private_chain_overlay(path: Path | None = None) -> dict[str, Any]:
    target = path or PRIVATE_CHAIN_OVERLAY_PATH
    if not target.is_file():
        return {"chain_templates": []}
    try:
        overlay = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"private skill priority overlay is unreadable: {exc}") from exc
    if not isinstance(overlay, dict):
        raise ValueError("private skill priority overlay must be a JSON object")
    rows = overlay.get("chain_templates", [])
    if not isinstance(rows, list):
        raise ValueError("private skill priority overlay chain_templates must be a list")
    return {"chain_templates": rows}


def _merge_private_chain_overlay(payload: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    base_rows = payload.get("chain_templates", [])
    extra_rows = overlay.get("chain_templates", [])
    if not isinstance(base_rows, list) or not isinstance(extra_rows, list):
        raise ValueError("skill priority chain templates must be lists")

    existing = {
        str(row.get("chain_id") or "").strip()
        for row in base_rows
        if isinstance(row, dict) and str(row.get("chain_id") or "").strip()
    }
    merged = list(base_rows)
    for row in extra_rows:
        if not isinstance(row, dict):
            raise ValueError("private skill priority overlay contains a non-object chain template")
        chain_id = str(row.get("chain_id") or "").strip()
        if not chain_id:
            raise ValueError("private skill priority overlay chain_id is required")
        if chain_id in existing:
            raise ValueError(f"private skill priority overlay may not replace canonical chain {chain_id!r}")
        existing.add(chain_id)
        merged.append(row)

    result = dict(payload)
    result["chain_templates"] = merged
    return result


def _overlay_stamp() -> tuple[int, int] | None:
    """Filesystem stamp for the private chain overlay.

    Folded into the contract cache key so a Leadrin authority update on disk
    takes effect in a long-running process without a restart.
    """
    try:
        stat = PRIVATE_CHAIN_OVERLAY_PATH.stat()
    except OSError:
        return None
    return (stat.st_mtime_ns, stat.st_size)


@lru_cache(maxsize=128)
def _cached_priority_contract(
    path: Path | None, overlay_stamp: tuple[int, int] | None
) -> dict[str, Any]:
    target = path or CONTRACT_PATH
    if not target.is_file():
        return {
            "version": 1,
            "priority_skills": [],
            "chain_templates": [],
            "continuity_basis": [],
            "active_participants": [],
            "bonus_rules": {},
        }
    payload = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("skill priority contract must be a JSON object")
    payload.setdefault("priority_skills", [])
    payload.setdefault("chain_templates", [])
    payload.setdefault("continuity_basis", [])
    payload.setdefault("active_participants", [])
    payload.setdefault("bonus_rules", {})
    if path is None:
        payload = _merge_private_chain_overlay(payload, _load_private_chain_overlay())
    return payload


def load_priority_contract(path: Path | None = None) -> dict[str, Any]:
    """Load the skill priority contract, merging the private chain overlay.

    The private overlay file's mtime/size is part of the cache key, so edits
    to ``skill_arbiter/private/skill-priority-chain-overlay.json`` are picked
    up by long-running processes without a restart.
    """
    stamp = _overlay_stamp() if path is None else None
    return _cached_priority_contract(path, stamp)


# Preserve the historical cache-management surface used by tests and operators.
load_priority_contract.cache_clear = _cached_priority_contract.cache_clear  # type: ignore[attr-defined]
load_priority_contract.cache_info = _cached_priority_contract.cache_info  # type: ignore[attr-defined]


def priority_skill_rows(contract: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    payload = contract or load_priority_contract()
    rows = payload.get("priority_skills")
    if not isinstance(rows, list):
        return []
    normalized: list[dict[str, Any]] = []
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            continue
        name = str(row.get("name") or "").strip()
        if not name:
            continue
        normalized.append(
            {
                "name": name,
                "priority_rank": int(row.get("priority_rank") or index),
                "tier": str(row.get("tier") or "standard").strip(),
                "role": str(row.get("role") or "execution").strip(),
                "priority_reason": str(row.get("priority_reason") or "").strip(),
                "valid_chain": _unique_names(list(row.get("valid_chain") or [])),
                "loopback_to": str(row.get("loopback_to") or "skill-hub").strip() or "skill-hub",
                "loopback_reason": str(row.get("loopback_reason") or "").strip(),
            }
        )
    normalized.sort(key=lambda item: (int(item["priority_rank"]), str(item["name"])))
    return normalized


def priority_lookup(contract: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
    return {row["name"]: row for row in priority_skill_rows(contract)}


def priority_chain_templates(contract: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    payload = contract or load_priority_contract()
    rows = payload.get("chain_templates")
    if not isinstance(rows, list):
        return []
    templates: list[dict[str, Any]] = []
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            continue
        chain_id = str(row.get("chain_id") or "").strip()
        if not chain_id:
            continue
        normalized = {
            "chain_id": chain_id,
            "label": str(row.get("label") or chain_id.replace("-", " ")).strip(),
            "priority_rank": int(row.get("priority_rank") or index),
            "skills": _unique_names(list(row.get("skills") or [])),
            "loopback_to": str(row.get("loopback_to") or "skill-hub").strip() or "skill-hub",
            "loopback_reason": str(row.get("loopback_reason") or "").strip(),
        }
        private_identity = row.get("private_identity")
        if isinstance(private_identity, dict):
            normalized["private_identity"] = dict(private_identity)
        templates.append(normalized)
    templates.sort(key=lambda item: (int(item["priority_rank"]), str(item["chain_id"])))
    return templates


def top_priority_chain(contract: dict[str, Any] | None = None) -> list[str]:
    templates = priority_chain_templates(contract)
    if not templates:
        return [row["name"] for row in priority_skill_rows(contract)]
    return list(templates[0]["skills"])


def active_participants(contract: dict[str, Any] | None = None) -> list[str]:
    payload = contract or load_priority_contract()
    return _unique_names(list(payload.get("active_participants") or []))


def bonus_rules(contract: dict[str, Any] | None = None) -> dict[str, float]:
    payload = contract or load_priority_contract()
    row = payload.get("bonus_rules")
    if not isinstance(row, dict):
        row = {}
    return {
        "new_skill_discovery_bonus_xp": float(row.get("new_skill_discovery_bonus_xp") or 60),
        "config_update_level_up_bonus_xp": float(row.get("config_update_level_up_bonus_xp") or 125),
        "over_skill_threshold": float(row.get("over_skill_threshold") or 10),
        "over_skill_base_multiplier": float(row.get("over_skill_base_multiplier") or 2.0),
        "over_skill_build_up_per_skill": float(row.get("over_skill_build_up_per_skill") or 0.1),
    }


def priority_metadata(
    skill_name: str,
    *,
    row: dict[str, object] | None = None,
    quest_xp: int = 0,
    contract: dict[str, Any] | None = None,
) -> dict[str, Any]:
    lookup = priority_lookup(contract)
    contract_row = lookup.get(skill_name)
    if contract_row:
        rank = int(contract_row["priority_rank"])
        return {
            "name": skill_name,
            "priority_rank": rank,
            "priority_score": max(0, 5000 - (rank * 100)) + max(0, quest_xp),
            "tier": str(contract_row["tier"]),
            "role": str(contract_row["role"]),
            "priority_reason": str(contract_row["priority_reason"]),
            "valid_chain": list(contract_row["valid_chain"]),
            "loopback_to": str(contract_row["loopback_to"]),
            "loopback_reason": str(contract_row["loopback_reason"]),
        }

    base_score = 100 + max(0, quest_xp)
    reasons: list[str] = []
    source_type = ""
    ownership = ""
    drift_state = ""
    notes: set[str] = set()
    if isinstance(row, dict):
        source_type = str(row.get("source_type") or "")
        ownership = str(row.get("ownership") or "")
        drift_state = str(row.get("drift_state") or "")
        notes = {str(item) for item in (row.get("notes") or [])}
        if "recent_work_relevant" in notes:
            base_score += 220
            reasons.append("recent_work_relevant")
        if source_type == "overlay_candidate":
            base_score += 180
            reasons.append("overlay_candidate")
        if ownership == "repo_owned":
            base_score += 120
            reasons.append("repo_owned")
        if drift_state == "missing_local_builtin":
            base_score += 80
            reasons.append("missing_local_builtin")
    if skill_name == "session-logs":
        base_score += 160
        reasons.append("continuity_history_support")
    return {
        "name": skill_name,
        "priority_rank": 999,
        "priority_score": base_score,
        "tier": "derived",
        "role": "execution",
        "priority_reason": ", ".join(reasons) if reasons else "derived fallback ranking",
        "valid_chain": [],
        "loopback_to": "skill-hub",
        "loopback_reason": "Derived-ranked skills loop back through the hub when they change the plan.",
    }


def rank_inventory_skills(
    inventory: dict[str, object],
    *,
    quest_status: dict[str, Any] | None = None,
    contract: dict[str, Any] | None = None,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    contract_payload = contract or load_priority_contract()
    quest_xp_by_skill: dict[str, int] = {}
    if isinstance(quest_status, dict):
        rows = quest_status.get("top_skills")
        if isinstance(rows, list):
            for row in rows:
                if not isinstance(row, dict):
                    continue
                name = str(row.get("name") or "").strip()
                xp = int(row.get("quest_xp") or 0)
                if name:
                    quest_xp_by_skill[name] = xp

    ranked: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in inventory.get("skills", []):
        if not isinstance(row, dict):
            continue
        name = str(row.get("name") or "").strip()
        if not name:
            continue
        seen.add(name)
        meta = priority_metadata(name, row=row, quest_xp=quest_xp_by_skill.get(name, 0), contract=contract_payload)
        ranked.append(
            {
                "name": name,
                "priority_rank": int(meta["priority_rank"]),
                "priority_score": int(meta["priority_score"]),
                "tier": str(meta["tier"]),
                "role": str(meta["role"]),
                "priority_reason": str(meta["priority_reason"]),
                "valid_chain": list(meta["valid_chain"]),
                "loopback_to": str(meta["loopback_to"]),
                "loopback_reason": str(meta["loopback_reason"]),
                "quest_xp": int(quest_xp_by_skill.get(name, 0)),
                "source_type": str(row.get("source_type") or ""),
                "ownership": str(row.get("ownership") or ""),
            }
        )

    for row in priority_skill_rows(contract_payload):
        name = str(row["name"])
        if name in seen:
            continue
        meta = priority_metadata(name, quest_xp=quest_xp_by_skill.get(name, 0), contract=contract_payload)
        ranked.append(
            {
                "name": name,
                "priority_rank": int(meta["priority_rank"]),
                "priority_score": int(meta["priority_score"]),
                "tier": str(meta["tier"]),
                "role": str(meta["role"]),
                "priority_reason": str(meta["priority_reason"]),
                "valid_chain": list(meta["valid_chain"]),
                "loopback_to": str(meta["loopback_to"]),
                "loopback_reason": str(meta["loopback_reason"]),
                "quest_xp": int(quest_xp_by_skill.get(name, 0)),
                "source_type": "priority_contract",
                "ownership": "repo_owned",
            }
        )

    ranked.sort(key=lambda item: (-int(item["priority_score"]), int(item["priority_rank"]), str(item["name"])))
    if limit is not None:
        return ranked[: max(1, limit)]
    return ranked
