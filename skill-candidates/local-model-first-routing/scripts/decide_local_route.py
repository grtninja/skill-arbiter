#!/usr/bin/env python3
"""Validate an operator-selected local or hosted route without substitution."""

from __future__ import annotations

import json
import sys
from typing import Any


class LocalRoutePolicyError(ValueError):
    """Raised when a production route has no usable operator selection."""


WORKSTATION_MODES = {"active-work", "gaming-safe", "low-vram", "heavy-local-ai", "bench"}
LOCAL_FIELDS = (
    "tool_compatible",
    "windows_root_ready",
    "model_resident",
    "gpu_resource_lease",
    "continuity_suitable",
    "vram_margin_sufficient",
    "current_load_compatible",
)


def _legacy_selection(case: dict[str, Any]) -> dict[str, str]:
    """Keep only named fixture compatibility; production must select explicitly."""
    return {
        "model_id": "admitted_local_worker" if case.get("tool_compatible") else "gpt-5.6-terra",
        "route": "fixture://local" if case.get("tool_compatible") else "fixture://hosted",
        "route_family": "local" if case.get("tool_compatible") else "hosted",
        "requested_tier": "admitted_local_worker" if case.get("tool_compatible") else "terra_expert",
        "reasoning_effort": "low" if case.get("tool_compatible") else "medium",
        "workstation_mode": "active-work",
    }


def validate_selection(case: dict[str, Any]) -> dict[str, str]:
    selection = case.get("operator_selection")
    if selection is None:
        if case.get("backward_compat_fixture"):
            return _legacy_selection(case)
        raise LocalRoutePolicyError("operator_selection is required for production local-route validation")
    if not isinstance(selection, dict):
        raise LocalRoutePolicyError("operator_selection must be an object")
    required = ("model_id", "route", "route_family", "requested_tier", "reasoning_effort", "workstation_mode")
    missing = [field for field in required if not isinstance(selection.get(field), str) or not selection[field]]
    if missing:
        raise LocalRoutePolicyError("operator_selection missing required fields: " + ", ".join(missing))
    if selection["route_family"] not in {"local", "hosted"}:
        raise LocalRoutePolicyError("operator_selection.route_family must be local or hosted")
    if selection["workstation_mode"] not in WORKSTATION_MODES:
        raise LocalRoutePolicyError("operator_selection.workstation_mode is invalid")
    return selection


def decide(case: dict[str, Any]) -> dict[str, Any]:
    if case.get("operator_intent_verified") is not True:
        raise LocalRoutePolicyError("operator intent must be verified before routing")
    selection = validate_selection(case)
    # Evidence is admitted only as an explicit JSON boolean true.  Missing
    # values and truthy stand-ins such as "true", "false", 1, or 0 fail
    # closed instead of inheriting an optimistic default.
    local_checks = {field: case.get(field) is True for field in LOCAL_FIELDS}
    blockers: list[str] = []
    if selection["route_family"] == "local":
        blockers.extend(field for field, passed in local_checks.items() if not passed)
        if selection["workstation_mode"] in {"gaming-safe", "low-vram"}:
            blockers.append(f"workstation_mode_{selection['workstation_mode']}_requires_resource_review")
    else:
        capabilities = case.get("hosted_capabilities_compatible")
        if capabilities is not True:
            blockers.append("hosted_capabilities_incompatible")

    state = "selected_route_ready" if not blockers else "selected_route_blocked"
    return {
        "task_class": case["task_class"],
        "selected_model": selection["model_id"],
        "selected_route": selection["route"],
        "selected_route_family": selection["route_family"],
        "selected_tier": selection["requested_tier"],
        "reasoning_effort": selection["reasoning_effort"],
        "workstation_mode": selection["workstation_mode"],
        "selected_route_state": state,
        "selected_route_blockers": blockers,
        "local_or_hosted_reason": "operator-selected route validated against current local capability/load evidence",
        "fallback_order": [],
        "budget_stop_condition": "stop if the explicit selection is missing or the selected route is blocked; never substitute another model",
        "operator_intent_verified": True,
        "result_acceptance_state": "operator_review_pending",
    }


if __name__ == "__main__":
    print(json.dumps([decide(x) for x in json.load(open(sys.argv[1], encoding="utf-8"))], indent=2))
