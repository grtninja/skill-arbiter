"""Bounded local-capability selection for STARFRAME tool leases.

This module deliberately separates the ability to send a response from the
availability of any optional integration.  It is a pure policy surface: it
does not start workers, load models, mutate MCP configuration, or select a
remote fallback.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Iterable, Optional


class CapabilityDecision(str, Enum):
    """The only outcomes an operation-resolution caller may surface."""

    AVAILABLE_LOCAL_CAPABILITY = "available_local_capability"
    CANDIDATE_VALIDATION_NEEDED = "candidate_validation_needed"
    UNAVAILABLE_ROUTE = "unavailable_route"
    NO_SAFE_LOCAL_CAPABILITY = "no_safe_local_capability"


class CostTier(str, Enum):
    """Explicit execution tiers. Spark is deliberately absent/retired."""

    LOCAL = "local"
    LUNA_HIGH = "luna_high"
    TERRA_MEDIUM_HIGH = "terra_medium_high"
    SOL_HIGH = "sol_high"


@dataclass(frozen=True)
class Capability:
    """A declared tool/model/service capability; no runtime assertion."""

    capability_id: str
    operation: str
    is_local: bool
    safe_for_operation: bool
    route_available: bool
    requires_candidate_validation: bool = False
    optional_integration: bool = False
    integration_healthy: bool = True
    cost_tier: CostTier = CostTier.LOCAL


@dataclass(frozen=True)
class CapabilityResolution:
    """A single-worker operation decision with non-blocking Send semantics."""

    operation: str
    decision: CapabilityDecision
    selected_capability_id: Optional[str]
    send_enabled: bool
    max_parallel_workers: int
    note: str


def _safe_local_matches(
    operation: str, capabilities: Iterable[Capability]
) -> list[Capability]:
    return [
        item
        for item in capabilities
        if item.operation == operation and item.is_local and item.safe_for_operation
    ]


def resolve_capability(
    operation: str,
    capabilities: Iterable[Capability],
    *,
    send_route_healthy: bool,
) -> CapabilityResolution:
    """Resolve one requested operation without hidden fallback or fanout.

    ``send_route_healthy`` represents the independently verified conversation
    send surface.  A failed *optional* integration is never allowed to turn a
    healthy Send surface off.  Candidate rows return a validation state rather
    than being silently executed; unsafe or remote-only rows cannot be used as
    a local substitute.
    """

    matching = [item for item in capabilities if item.operation == operation]
    safe_local = _safe_local_matches(operation, matching)
    healthy_available = [
        item
        for item in safe_local
        if item.route_available and (not item.optional_integration or item.integration_healthy)
    ]
    if healthy_available:
        selected = healthy_available[0]
        return CapabilityResolution(
            operation=operation,
            decision=CapabilityDecision.AVAILABLE_LOCAL_CAPABILITY,
            selected_capability_id=selected.capability_id,
            send_enabled=send_route_healthy,
            max_parallel_workers=1,
            note="Selected one verified local capability; no implicit fanout.",
        )

    candidates = [item for item in safe_local if item.requires_candidate_validation]
    if candidates:
        return CapabilityResolution(
            operation=operation,
            decision=CapabilityDecision.CANDIDATE_VALIDATION_NEEDED,
            selected_capability_id=candidates[0].capability_id,
            send_enabled=send_route_healthy,
            max_parallel_workers=1,
            note="Local candidate exists but requires isolated validation before use.",
        )

    if safe_local:
        return CapabilityResolution(
            operation=operation,
            decision=CapabilityDecision.UNAVAILABLE_ROUTE,
            selected_capability_id=None,
            send_enabled=send_route_healthy,
            max_parallel_workers=1,
            note="A safe local capability is declared but its route is unavailable.",
        )

    return CapabilityResolution(
        operation=operation,
        decision=CapabilityDecision.NO_SAFE_LOCAL_CAPABILITY,
        selected_capability_id=None,
        send_enabled=send_route_healthy,
        max_parallel_workers=1,
        note="No safe local capability is declared; do not silently use remote fallback.",
    )
