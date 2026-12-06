from __future__ import annotations

from typing import Any

TERMINAL_OUTCOMES = {"success", "partial", "blocked", "failed"}
FOLLOW_UP_OUTCOMES = {"partial", "blocked", "failed"}

_SUBMIT_STATES = {
    "success": "submitted",
    "partial": "partial",
    "blocked": "blocked",
    "failed": "failed",
}

_DELIVERY_STATES = {
    "success": "succeeded",
    "partial": "partial",
    "blocked": "blocked",
    "failed": "failed",
}


def build_outcome_semantics(
    outcome: str,
    *,
    scope: str,
    final_outcome: str = "",
    deliverables: list[str] | None = None,
    evidence: list[str] | None = None,
) -> dict[str, Any]:
    """Return explicit delivery/submit semantics for an accepted outcome.

    The historical API stores compact outcome strings. This helper keeps those
    strings stable while adding machine-readable semantics for local agents,
    review bots, and third-party-reference parity lanes that need to distinguish
    a submitted result from a partial, blocked, or failed delivery.
    """

    normalized = str(outcome or "").strip().lower()
    deliverable_rows = [str(item or "").strip() for item in (deliverables or []) if str(item or "").strip()]
    evidence_rows = [str(item or "").strip() for item in (evidence or []) if str(item or "").strip()]
    has_summary = bool(str(final_outcome or "").strip())

    return {
        "scope": str(scope or "").strip().lower(),
        "outcome": normalized,
        "delivery_state": _DELIVERY_STATES.get(normalized, "unknown"),
        "submit_state": _SUBMIT_STATES.get(normalized, "unknown"),
        "delivery_succeeded": normalized == "success",
        "terminal": normalized in TERMINAL_OUTCOMES,
        "needs_follow_up": normalized in FOLLOW_UP_OUTCOMES,
        "has_final_outcome": has_summary,
        "has_deliverables": bool(deliverable_rows),
        "has_evidence": bool(evidence_rows),
        "deliverable_count": len(deliverable_rows),
        "evidence_count": len(evidence_rows),
    }
