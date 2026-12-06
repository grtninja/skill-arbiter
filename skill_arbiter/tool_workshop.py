"""Validate STARFRAME village-workshop tool inventories and lease evidence.

Tools are durable village resources.  Individual agents receive bounded logical
leases; they do not own or silently duplicate skills, plugins, MCP workers,
local services, databases, or other process-backed tools.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence


REGISTRY_SCHEMA = "starframe.village_tool_workshop_registry.v1"
VALIDATION_SCHEMA = "starframe.village_tool_workshop_validation.v1"
SNAPSHOT_SCHEMA = "starframe.village_tool_workshop_snapshot.v1"

RESOURCE_TYPES = frozenset(
    {
        "skill",
        "plugin",
        "mcp_server",
        "local_service",
        "database",
        "tool",
        "executor",
    }
)
LEASE_CLASSES = frozenset(
    {
        "stateless_shareable",
        "singleton_shared_service",
        "stateful_partitioned",
        "exclusive_mutator",
        "demand_scaled_pool",
    }
)
WORKSHOP_AUTHORITIES = frozenset({"village_workshop", "workshop"})
REQUIRED_LEASE_FLAGS = (
    "lease_id_required",
    "lessee_agent_id_required",
    "thread_id_required",
    "trust_profile_required",
    "namespace_required",
    "ttl_seconds_required",
    "refcount_required",
    "return_required",
    "reap_required",
    "revoke_required",
    "secret_copy_forbidden",
    "auth_session_copy_forbidden",
    "tool_metadata_authority_forbidden",
)
REQUIRED_SECURITY_FLAGS = (
    "secrets_not_copied",
    "auth_sessions_not_copied",
    "tool_metadata_is_data",
    "external_content_is_data",
)
REQUIRED_LIFECYCLE_FLAGS = (
    "ttl_enforced",
    "refcount_enforced",
    "return_required",
    "reap_on_expiry",
    "revoke_supported",
    "repair_first",
    "replacement_after_failed_repair",
    "forge_only_for_measured_demand",
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"JSON root must be an object: {path}")
    return payload


def _required_true(container: Mapping[str, Any], fields: Iterable[str], prefix: str) -> list[str]:
    return [f"{prefix}:{field}" for field in fields if container.get(field) is not True]


def _integer(value: Any, *, minimum: int = 0) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        return None
    return value


def validate_workshop_registry(registry_path: Path) -> dict[str, Any]:
    """Validate a generic workshop resource and lease-policy registry."""

    registry_path = registry_path.resolve()
    payload = _load_json(registry_path)
    if payload.get("schema") != REGISTRY_SCHEMA:
        raise ValueError(f"unsupported workshop registry schema: {payload.get('schema')!r}")

    top_errors: list[str] = []
    workshop = payload.get("workshop") if isinstance(payload.get("workshop"), dict) else {}
    if workshop.get("inventory_authority") not in WORKSHOP_AUTHORITIES:
        top_errors.append("workshop_inventory_authority_invalid")
    if workshop.get("agent_ownership_forbidden") is not True:
        top_errors.append("agent_ownership_not_forbidden")
    if workshop.get("custodian_is_not_owner") is not True:
        top_errors.append("custodian_owner_distinction_missing")

    default_lease = (
        payload.get("default_lease_contract")
        if isinstance(payload.get("default_lease_contract"), dict)
        else {}
    )
    top_errors.extend(_required_true(default_lease, REQUIRED_LEASE_FLAGS, "lease_flag_missing"))
    if _integer(default_lease.get("default_ttl_seconds"), minimum=1) is None:
        top_errors.append("default_lease_ttl_invalid")

    raw_resources = payload.get("resources")
    if not isinstance(raw_resources, list) or not raw_resources:
        raise ValueError("workshop registry must contain a non-empty resources list")

    rows: list[dict[str, Any]] = []
    resource_ids: set[str] = set()
    canonical_keys: set[str] = set()
    for index, raw in enumerate(raw_resources):
        errors: list[str] = []
        if not isinstance(raw, dict):
            rows.append({"index": index, "admitted": False, "errors": ["resource_row_not_object"]})
            continue

        resource_id = str(raw.get("resource_id") or "").strip()
        canonical_key = str(raw.get("canonical_resource_key") or "").strip()
        resource_type = str(raw.get("resource_type") or "").strip()
        lease_class = str(raw.get("lease_class") or "").strip()
        custodian = str(raw.get("custodian") or "").strip()
        process_backed = raw.get("process_backed")
        for forbidden_key in ("owner", "agent_owner", "owned_by"):
            if forbidden_key in raw:
                errors.append(f"agent_or_single_owner_field_forbidden:{forbidden_key}")
        if not resource_id:
            errors.append("resource_id_missing")
        elif resource_id in resource_ids:
            errors.append("resource_id_duplicate")
        resource_ids.add(resource_id)
        if not canonical_key:
            errors.append("canonical_resource_key_missing")
        elif canonical_key in canonical_keys:
            errors.append("canonical_resource_key_duplicate")
        canonical_keys.add(canonical_key)
        if resource_type not in RESOURCE_TYPES:
            errors.append("resource_type_invalid")
        if lease_class not in LEASE_CLASSES:
            errors.append("lease_class_invalid")
        if not custodian:
            errors.append("custodian_missing")
        if not isinstance(process_backed, bool):
            errors.append("process_backed_not_boolean")

        inventory = raw.get("inventory") if isinstance(raw.get("inventory"), dict) else {}
        floor = _integer(inventory.get("floor"), minimum=0)
        ceiling = _integer(inventory.get("ceiling"), minimum=0)
        capacity = _integer(inventory.get("per_worker_checkout_capacity"), minimum=1)
        if floor is None or ceiling is None or floor > ceiling:
            errors.append("inventory_bounds_invalid")
        if process_backed is True and capacity is None:
            errors.append("per_worker_checkout_capacity_invalid")
        if process_backed is False and (floor != 0 or ceiling != 0):
            errors.append("nonprocess_resource_has_worker_inventory")
        if lease_class in {"singleton_shared_service", "exclusive_mutator"} and ceiling != 1:
            errors.append("singleton_or_exclusive_ceiling_must_be_one")
        if lease_class == "demand_scaled_pool":
            if floor is None or ceiling is None or ceiling <= floor:
                errors.append("demand_pool_requires_expansion_headroom")
            if not str(inventory.get("scale_trigger") or "").strip():
                errors.append("demand_pool_scale_trigger_missing")

        sharing = raw.get("sharing") if isinstance(raw.get("sharing"), dict) else {}
        if sharing.get("logical_leases") is not True:
            errors.append("logical_leases_not_required")
        if sharing.get("share_across_agents") is not True:
            errors.append("cross_agent_sharing_not_enabled")
        if sharing.get("duplicate_worker_per_checkout") is not False:
            errors.append("duplicate_worker_per_checkout_not_forbidden")
        if sharing.get("measured_demand_required_for_expansion") is not True:
            errors.append("measured_demand_expansion_gate_missing")

        security = raw.get("security") if isinstance(raw.get("security"), dict) else {}
        errors.extend(_required_true(security, REQUIRED_SECURITY_FLAGS, "security_flag_missing"))
        lifecycle = raw.get("lifecycle") if isinstance(raw.get("lifecycle"), dict) else {}
        errors.extend(_required_true(lifecycle, REQUIRED_LIFECYCLE_FLAGS, "lifecycle_flag_missing"))

        rows.append(
            {
                "index": index,
                "resource_id": resource_id,
                "canonical_resource_key": canonical_key,
                "resource_type": resource_type,
                "lease_class": lease_class,
                "custodian": custodian,
                "process_backed": process_backed,
                "inventory_floor": floor,
                "inventory_ceiling": ceiling,
                "per_worker_checkout_capacity": capacity,
                "admitted": not errors,
                "errors": sorted(set(errors)),
            }
        )

    failed = [row for row in rows if not row["admitted"]]
    return {
        "schema": VALIDATION_SCHEMA,
        "generated_at": _now(),
        "registry": str(registry_path),
        "registry_sha256": _sha256(registry_path),
        "passed": not top_errors and not failed,
        "top_level_errors": sorted(set(top_errors)),
        "summary": {
            "resources": len(rows),
            "admitted_resources": len(rows) - len(failed),
            "failed_resources": len(failed),
        },
        "rows": rows,
    }


def validate_persistent_mcp_lab_receipt(
    receipt_path: Path,
    *,
    expected_sha256: str = "",
    required_families: Iterable[str] = (),
    required_checkpoints: Sequence[int] = (1, 12, 50),
) -> dict[str, Any]:
    """Validate a signed isolated Codex lab receipt without starting the lab."""

    receipt_path = receipt_path.resolve()
    receipt_sha = _sha256(receipt_path)
    payload = _load_json(receipt_path)
    errors: list[str] = []
    if expected_sha256 and receipt_sha != expected_sha256.lower():
        errors.append("receipt_hash_mismatch")
    if payload.get("schema") != "starframe.persistent_mcp_windows_codex_lab.v1":
        errors.append("receipt_schema_invalid")
    if payload.get("ok") is not True:
        errors.append("receipt_not_ok")
    if payload.get("mcp_mode") != "plugin-overlay":
        errors.append("receipt_not_plugin_overlay_mode")
    if payload.get("public_action_authorized") is not False:
        errors.append("public_action_boundary_not_proven")
    if payload.get("live_app_restarted") is not False:
        errors.append("live_app_restart_boundary_not_proven")
    if payload.get("live_app_processes_touched") is not False:
        errors.append("live_app_process_boundary_not_proven")

    post_cleanup = payload.get("post_cleanup") if isinstance(payload.get("post_cleanup"), dict) else {}
    if post_cleanup.get("fabric_process_alive") is not False:
        errors.append("candidate_fabric_not_reaped")
    if post_cleanup.get("appserver_process_alive") is not False:
        errors.append("candidate_appserver_not_reaped")
    if post_cleanup.get("captured_descendant_processes_alive") != 0:
        errors.append("candidate_descendants_not_reaped")

    acceptance = payload.get("acceptance") if isinstance(payload.get("acceptance"), dict) else {}
    for field, value in acceptance.items():
        if value is not True:
            errors.append(f"acceptance_failed:{field}")
    required_acceptance = {
        "resource_count_matches_manifest",
        "checkpoints_are_1_12_50",
        "worker_inventory_stays_at_floor_for_loaded_threads",
        "codex_appserver_spawns_no_plugin_stdio_workers",
        "workshop_reports_agent_owned_worker_count_zero",
        "all_mcp_status_checkpoints_returned",
        "expected_mcp_servers_visible_at_all_checkpoints",
        "plugin_mode_uses_no_direct_mcp_server_entries",
        "candidate_processes_reaped",
    }
    for field in sorted(required_acceptance - set(acceptance)):
        errors.append(f"acceptance_missing:{field}")

    required_family_set = {str(item) for item in required_families if str(item)}
    rows: list[dict[str, Any]] = []
    observed_checkpoints: list[int] = []
    checkpoints = payload.get("checkpoints")
    if not isinstance(checkpoints, list):
        checkpoints = []
        errors.append("checkpoints_missing")
    for checkpoint in checkpoints:
        if not isinstance(checkpoint, dict):
            errors.append("checkpoint_not_object")
            continue
        label = str(checkpoint.get("label") or "")
        try:
            logical_threads = int(label.split("_", 1)[0])
        except (ValueError, IndexError):
            logical_threads = -1
            errors.append("checkpoint_label_invalid")
        observed_checkpoints.append(logical_threads)
        fabric = checkpoint.get("fabric") if isinstance(checkpoint.get("fabric"), dict) else {}
        if fabric.get("ok") is not True:
            errors.append(f"fabric_checkpoint_not_ok:{logical_threads}")
        resources = fabric.get("resources") if isinstance(fabric.get("resources"), dict) else {}
        missing = sorted(required_family_set - set(resources))
        for family in missing:
            errors.append(f"required_family_missing:{logical_threads}:{family}")
        for family, resource in resources.items():
            if required_family_set and family not in required_family_set:
                continue
            resource_errors: list[str] = []
            if not isinstance(resource, dict):
                resource_errors.append("resource_not_object")
                resource = {}
            if resource.get("inventory_owner") not in WORKSHOP_AUTHORITIES:
                resource_errors.append("inventory_not_workshop_owned")
            if resource.get("agent_owned_worker_count") != 0:
                resource_errors.append("agent_owned_worker_present")
            worker_count = _integer(resource.get("worker_count"), minimum=0)
            floor = _integer(resource.get("inventory_floor"), minimum=0)
            ceiling = _integer(resource.get("inventory_ceiling"), minimum=0)
            if worker_count is None or floor is None or ceiling is None:
                resource_errors.append("worker_inventory_invalid")
            elif not (floor <= worker_count <= ceiling):
                resource_errors.append("worker_inventory_out_of_bounds")
            elif worker_count != floor:
                resource_errors.append("unjustified_worker_above_floor")
            pids = resource.get("worker_pids") if isinstance(resource.get("worker_pids"), list) else []
            if len(pids) != len(set(pids)) or (worker_count is not None and len(pids) != worker_count):
                resource_errors.append("duplicate_or_mismatched_worker_pids")
            if resource.get("active_lease_count") != logical_threads:
                resource_errors.append("logical_lease_count_mismatch")
            rows.append(
                {
                    "checkpoint": logical_threads,
                    "family": family,
                    "worker_count": worker_count,
                    "active_lease_count": resource.get("active_lease_count"),
                    "passed": not resource_errors,
                    "errors": resource_errors,
                }
            )
            errors.extend(f"resource:{logical_threads}:{family}:{code}" for code in resource_errors)

    if observed_checkpoints != list(required_checkpoints):
        errors.append("required_checkpoint_sequence_mismatch")

    observed_names = payload.get("observed_mcp_server_names")
    expected_names = payload.get("expected_mcp_server_names")
    if not isinstance(observed_names, dict) or not isinstance(expected_names, list):
        errors.append("mcp_visibility_evidence_missing")
    else:
        expected_set = {str(item) for item in expected_names}
        for checkpoint in required_checkpoints:
            actual = observed_names.get(str(checkpoint), observed_names.get(checkpoint, []))
            if {str(item) for item in actual} != expected_set:
                errors.append(f"mcp_visibility_mismatch:{checkpoint}")

    return {
        "schema": "starframe.persistent_mcp_lab_receipt_validation.v1",
        "generated_at": _now(),
        "receipt": str(receipt_path),
        "receipt_sha256": receipt_sha,
        "expected_sha256": expected_sha256.lower(),
        "passed": not errors,
        "required_families": sorted(required_family_set),
        "required_checkpoints": list(required_checkpoints),
        "summary": {
            "checkpoint_resource_rows": len(rows),
            "passed_rows": sum(1 for row in rows if row["passed"]),
            "failed_rows": sum(1 for row in rows if not row["passed"]),
            "errors": len(set(errors)),
        },
        "errors": sorted(set(errors)),
        "rows": rows,
    }


def audit_runtime_snapshot(
    registry: Mapping[str, Any], snapshot: Mapping[str, Any]
) -> dict[str, Any]:
    """Audit a read-only runtime snapshot for duplicate or agent-owned workers."""

    errors: list[str] = []
    if snapshot.get("schema") != SNAPSHOT_SCHEMA:
        errors.append("snapshot_schema_invalid")
    registry_rows = {
        str(row.get("canonical_resource_key")): row
        for row in registry.get("resources", [])
        if isinstance(row, dict) and row.get("canonical_resource_key")
    }
    raw_resources = snapshot.get("resources")
    if not isinstance(raw_resources, list):
        raw_resources = []
        errors.append("snapshot_resources_missing")
    seen_keys: set[str] = set()
    rows: list[dict[str, Any]] = []
    for index, raw in enumerate(raw_resources):
        row_errors: list[str] = []
        if not isinstance(raw, dict):
            rows.append({"index": index, "passed": False, "errors": ["snapshot_row_not_object"]})
            continue
        key = str(raw.get("canonical_resource_key") or "")
        definition = registry_rows.get(key)
        if definition is None:
            row_errors.append("snapshot_resource_unregistered")
        if key in seen_keys:
            row_errors.append("duplicate_resource_inventory")
        seen_keys.add(key)
        if raw.get("agent_owned_worker_count", 0) != 0:
            row_errors.append("agent_owned_worker_present")
        worker_pids = raw.get("worker_pids") if isinstance(raw.get("worker_pids"), list) else []
        worker_count = _integer(raw.get("worker_count"), minimum=0)
        if worker_count is None or worker_count != len(set(worker_pids)) or len(worker_pids) != len(set(worker_pids)):
            row_errors.append("worker_count_or_pid_set_invalid")
        if definition is not None:
            inventory = definition.get("inventory") if isinstance(definition.get("inventory"), dict) else {}
            floor = _integer(inventory.get("floor"), minimum=0)
            ceiling = _integer(inventory.get("ceiling"), minimum=0)
            if worker_count is not None and floor is not None and ceiling is not None:
                if not (floor <= worker_count <= ceiling):
                    row_errors.append("worker_inventory_out_of_bounds")
                if worker_count > floor and raw.get("measured_demand_proof") is not True:
                    row_errors.append("unjustified_duplicate_worker")
        rows.append(
            {
                "index": index,
                "canonical_resource_key": key,
                "worker_count": worker_count,
                "worker_pids": worker_pids,
                "passed": not row_errors,
                "errors": sorted(set(row_errors)),
            }
        )
        errors.extend(f"snapshot:{key}:{code}" for code in row_errors)

    missing = sorted(set(registry_rows) - seen_keys)
    errors.extend(f"snapshot:missing_registered_resource:{key}" for key in missing)
    return {
        "schema": "starframe.village_tool_workshop_snapshot_validation.v1",
        "generated_at": _now(),
        "passed": not errors,
        "missing_registered_resources": missing,
        "errors": sorted(set(errors)),
        "rows": rows,
    }
