from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Mapping

AUTHORITY_RANK = {
    "operator": 0,
    "canonical": 1,
    "upstream": 2,
    "derived": 3,
    "historical": 4,
}


def _stable_value(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


@dataclass(frozen=True)
class Claim:
    id: str
    subject: str
    predicate: str
    value: Any
    source: str
    authority: str = "derived"
    freshness: int = 0
    scope: str = "default"
    active: bool = True
    superseded_by: str | None = None

    @classmethod
    def from_mapping(cls, row: Mapping[str, Any]) -> "Claim":
        return cls(
            id=str(row["id"]),
            subject=str(row["subject"]),
            predicate=str(row["predicate"]),
            value=row.get("value"),
            source=str(row.get("source", "")),
            authority=str(row.get("authority", "derived")),
            freshness=int(row.get("freshness", 0)),
            scope=str(row.get("scope", "default")),
            active=bool(row.get("active", True)),
            superseded_by=(
                str(row["superseded_by"])
                if row.get("superseded_by") not in (None, "")
                else None
            ),
        )

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.scope, self.subject, self.predicate)

    @property
    def value_key(self) -> str:
        return _stable_value(self.value)

    @property
    def strength(self) -> tuple[int, int]:
        return (AUTHORITY_RANK.get(self.authority, 99), -self.freshness)


def analyze_packet(packet: Mapping[str, Any]) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    resolutions: list[dict[str, Any]] = []

    raw_claims = packet.get("claims", [])
    if not isinstance(raw_claims, list):
        return {
            "ok": False,
            "blocking_finding_count": 1,
            "findings": [{
                "severity": "critical",
                "code": "invalid_claims_container",
                "message": "claims must be a JSON array",
                "core_claim_ids": [],
            }],
            "resolutions": [],
        }

    claims: list[Claim] = []
    seen_ids: set[str] = set()
    for index, row in enumerate(raw_claims):
        try:
            claim = Claim.from_mapping(row)
        except (KeyError, TypeError, ValueError) as exc:
            findings.append({
                "severity": "critical",
                "code": "invalid_claim",
                "message": f"claim[{index}] is invalid: {exc}",
                "core_claim_ids": [],
            })
            continue

        if claim.id in seen_ids:
            findings.append({
                "severity": "critical",
                "code": "duplicate_claim_id",
                "message": f"duplicate claim id: {claim.id}",
                "core_claim_ids": [claim.id],
            })
            continue

        seen_ids.add(claim.id)
        claims.append(claim)

        if claim.authority not in AUTHORITY_RANK:
            findings.append({
                "severity": "high",
                "code": "unknown_authority",
                "message": f"{claim.id} has unknown authority tier {claim.authority!r}",
                "core_claim_ids": [claim.id],
            })

    by_id = {claim.id: claim for claim in claims}

    for claim in claims:
        if not claim.active or not claim.superseded_by:
            continue
        successor = by_id.get(claim.superseded_by)
        if successor is None:
            findings.append({
                "severity": "high",
                "code": "missing_superseding_claim",
                "message": (
                    f"{claim.id} declares superseded_by={claim.superseded_by} "
                    "but that claim is absent"
                ),
                "core_claim_ids": [claim.id],
            })
            continue
        if successor.active:
            findings.append({
                "severity": "high",
                "code": "superseded_claim_active",
                "message": (
                    f"{claim.id} is stale and still active; current claim is "
                    f"{successor.id}"
                ),
                "core_claim_ids": [claim.id, successor.id],
            })
            resolutions.append({
                "kind": "retire_stale_claim",
                "winner_claim_id": successor.id,
                "loser_claim_ids": [claim.id],
                "reason": "explicit supersession",
            })

    groups: dict[tuple[str, str, str], list[Claim]] = {}
    for claim in claims:
        if claim.active:
            groups.setdefault(claim.key, []).append(claim)

    for key, group in groups.items():
        values = {claim.value_key for claim in group}
        if len(values) <= 1:
            continue

        ranked = sorted(group, key=lambda claim: (claim.strength, claim.id))
        best_strength = ranked[0].strength
        strongest = [claim for claim in ranked if claim.strength == best_strength]
        strongest_values = {claim.value_key for claim in strongest}

        if len(strongest_values) > 1:
            first = strongest[0]
            conflicting = next(
                claim for claim in strongest
                if claim.value_key != first.value_key
            )
            core = [first.id, conflicting.id]
            related = [claim.id for claim in strongest]
            findings.append({
                "severity": "critical",
                "code": "unresolved_paradox",
                "message": (
                    f"equally authoritative and equally fresh claims disagree for "
                    f"{key[0]}::{key[1]}::{key[2]}"
                ),
                "core_claim_ids": core,
                "related_claim_ids": related,
            })
            resolutions.append({
                "kind": "authority_reconciliation_required",
                "winner_claim_id": None,
                "loser_claim_ids": core,
                "related_claim_ids": related,
                "reason": (
                    "no deterministic winner exists; repair the source-of-truth "
                    "or add explicit supersession before changing dependents"
                ),
            })
            continue

        winning_value = strongest[0].value_key
        winner = next(claim for claim in strongest if claim.value_key == winning_value)
        losers = [claim for claim in ranked if claim.value_key != winning_value]
        if not losers:
            continue

        for loser in losers:
            findings.append({
                "severity": "critical",
                "code": "stale_conflict",
                "message": (
                    f"{loser.id} conflicts with current claim {winner.id} for "
                    f"{key[0]}::{key[1]}::{key[2]}"
                ),
                "core_claim_ids": [winner.id, loser.id],
                "winner": {
                    "authority": winner.authority,
                    "freshness": winner.freshness,
                    "source": winner.source,
                    "value": winner.value,
                },
                "loser": {
                    "authority": loser.authority,
                    "freshness": loser.freshness,
                    "source": loser.source,
                    "value": loser.value,
                },
            })
            resolutions.append({
                "kind": "prefer_current_authority",
                "winner_claim_id": winner.id,
                "winner_value": winner.value,
                "loser_claim_ids": [loser.id],
                "reason": (
                    "newest explicit operator instruction first; otherwise authority "
                    "tier first and newest semantic generation within that tier"
                ),
            })

    active_ids = {claim.id for claim in claims if claim.active}
    relations = packet.get("relations", [])
    if not isinstance(relations, list):
        findings.append({
            "severity": "critical",
            "code": "invalid_relations_container",
            "message": "relations must be a JSON array",
            "core_claim_ids": [],
        })
        relations = []

    requires: dict[str, set[str]] = {}
    forbids: set[tuple[str, str]] = set()

    for index, relation in enumerate(relations):
        if not isinstance(relation, Mapping):
            findings.append({
                "severity": "high",
                "code": "invalid_relation",
                "message": f"relation[{index}] must be an object",
                "core_claim_ids": [],
            })
            continue

        relation_type = str(relation.get("type", ""))
        relation_id = str(relation.get("id", f"relation-{index}"))

        if relation_type == "mutually_exclusive":
            ids = [str(value) for value in relation.get("claims", [])]
            active = [claim_id for claim_id in ids if claim_id in active_ids]
            if len(active) > 1:
                findings.append({
                    "severity": "critical",
                    "code": "mutually_exclusive_claims_active",
                    "message": (
                        f"{relation_id} has mutually exclusive claims active "
                        "simultaneously"
                    ),
                    "core_claim_ids": active[:2],
                    "related_claim_ids": active,
                })

        elif relation_type == "requires":
            premise = str(relation.get("if", ""))
            required = str(relation.get("then", ""))
            requires.setdefault(premise, set()).add(required)
            if premise in active_ids and required not in active_ids:
                findings.append({
                    "severity": "critical",
                    "code": "required_claim_missing",
                    "message": (
                        f"{relation_id}: active claim {premise} requires "
                        f"inactive/missing claim {required}"
                    ),
                    "core_claim_ids": [premise, required],
                })

        elif relation_type == "forbids":
            premise = str(relation.get("if", ""))
            forbidden = str(relation.get("then", ""))
            forbids.add((premise, forbidden))
            if premise == forbidden and premise in active_ids:
                findings.append({
                    "severity": "critical",
                    "code": "self_negating_constraint",
                    "message": f"{relation_id}: {premise} forbids itself",
                    "core_claim_ids": [premise],
                })
            elif premise in active_ids and forbidden in active_ids:
                findings.append({
                    "severity": "critical",
                    "code": "forbidden_claim_active",
                    "message": (
                        f"{relation_id}: active claim {premise} forbids active "
                        f"claim {forbidden}"
                    ),
                    "core_claim_ids": [premise, forbidden],
                })

        else:
            findings.append({
                "severity": "high",
                "code": "unknown_relation_type",
                "message": f"{relation_id} has unknown relation type {relation_type!r}",
                "core_claim_ids": [],
            })

    # Compute transitive requirement closure to catch indirect nonsense such as
    # A requires B, B requires C, and C forbids A.
    for root in sorted(active_ids):
        closure = {root}
        queue = [root]
        while queue:
            current = queue.pop()
            for required in requires.get(current, set()):
                if required not in closure:
                    closure.add(required)
                    queue.append(required)

        for premise, forbidden in sorted(forbids):
            if premise in closure and forbidden in closure:
                core = sorted({root, premise, forbidden})
                findings.append({
                    "severity": "critical",
                    "code": "requirement_closure_paradox",
                    "message": (
                        f"{root} requires a closure containing both {premise} "
                        f"and forbidden claim {forbidden}"
                    ),
                    "core_claim_ids": core,
                })

    blocking = [
        finding
        for finding in findings
        if finding["severity"] in {"high", "critical"}
    ]
    return {
        "ok": not blocking,
        "blocking_finding_count": len(blocking),
        "findings": findings,
        "resolutions": resolutions,
    }
