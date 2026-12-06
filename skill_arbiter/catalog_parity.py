"""Catalog-parity check: SPC execution catalog vs Arbiter admitted set.

The Arbiter admitted set is the live install control state: the union of
``.whitelist.local`` and ``.immutable.local`` under the Codex skills home
(see ``skill_arbiter/candidate_parity.py`` and ``plugin_overlays.py``,
which read exactly those files). The SPC execution catalog's approved
set is the governance snapshot's ``control_state.whitelist`` +
``control_state.immutable`` (SPC ``evidence/skill_arbiter_governance.json``,
read by SPC ``app/local_agent_status_glue.py``).

Parity means those two sets are identical. The check FAILS CLOSED:
an empty side, a missing governance ``pass``, or any difference in
either direction is a failure, never a pass with a warning. A stale
governance snapshot must not silently keep executing the old approved
set while the Arbiter believes the new one.

This module is pure (no I/O except the small ``read_name_file`` /
``load_governance`` helpers the CLI uses) so both repos can carry the
same semantics without importing each other. SPC carries a mirror in
``app/catalog_parity.py``; keep the two in sync when this changes.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import json
from pathlib import Path
from typing import Any


def normalize_skill_names(values: object) -> list[str]:
    """Strip, de-duplicate, and sort skill names; drop empties."""
    if isinstance(values, str):
        values = [values]
    if not isinstance(values, (list, tuple, set, frozenset)):
        return []
    seen: set[str] = set()
    for value in values:
        name = str(value or "").strip()
        if name:
            seen.add(name)
    return sorted(seen)


def governance_approved_set(governance: Mapping[str, Any]) -> list[str]:
    """Approved set from a governance payload's control_state."""
    control_state = governance.get("control_state", {})
    if not isinstance(control_state, dict):
        return []
    names: list[object] = []
    for key in ("whitelist", "immutable"):
        raw = control_state.get(key, [])
        if isinstance(raw, list):
            names.extend(raw)
    return normalize_skill_names(names)


def check_catalog_parity(
    *,
    catalog_approved: Sequence[object],
    admitted: Sequence[object],
    governance_pass: bool | None = None,
) -> dict[str, Any]:
    """Compare the SPC catalog approved set with the Arbiter admitted set.

    Returns a report dict with ``ok`` False on any fail-closed condition:
    either side empty, any skill present on only one side, or a supplied
    ``governance_pass`` of False. ``ok`` is True only when both sides are
    non-empty and identical (and governance passed, when supplied).
    """
    approved = set(normalize_skill_names(catalog_approved))
    admitted_set = set(normalize_skill_names(admitted))
    reasons: list[str] = []
    if not approved:
        reasons.append("catalog_approved_set_empty")
    if not admitted_set:
        reasons.append("admitted_set_empty")
    if governance_pass is False:
        reasons.append("governance_not_passing")
    only_in_catalog = sorted(approved - admitted_set)
    only_in_admitted = sorted(admitted_set - approved)
    if only_in_catalog:
        reasons.append("skills_in_catalog_not_admitted")
    if only_in_admitted:
        reasons.append("admitted_skills_missing_from_catalog")
    ok = not reasons
    return {
        "ok": ok,
        "fail_closed": not ok,
        "approved_count": len(approved),
        "admitted_count": len(admitted_set),
        "approved_inventory": sorted(approved),
        "admitted_inventory": sorted(admitted_set),
        "only_in_catalog": only_in_catalog,
        "only_in_admitted": only_in_admitted,
        "reasons": reasons,
    }


def read_name_file(path: Path) -> set[str]:
    """Read one newline-per-name control file; missing file -> empty set."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return set()
    return {line.strip() for line in text.splitlines() if line.strip()}


def load_governance(path: Path) -> dict[str, Any]:
    """Load a governance JSON payload; raises ValueError when unusable."""
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"governance file unreadable: {path}: {exc}") from exc
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"governance file is not valid JSON: {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"governance file must be a JSON object: {path}")
    return payload
