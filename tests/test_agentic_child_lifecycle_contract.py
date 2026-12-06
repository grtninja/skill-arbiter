from __future__ import annotations

import json
from pathlib import Path

from scripts import ensure_nullclaw_agent


REPO_ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = REPO_ROOT / "docs" / "agentic-child-lifecycle-contract.json"


def test_agentic_child_lifecycle_contract_is_fail_closed() -> None:
    contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))

    assert contract["contract_id"] == "starframe.agentic_child_lifecycle.v1"
    assert contract["admission"] == "fail_closed"
    assert contract["fire_and_forget_allowed"] is False
    assert {
        "skill",
        "plugin",
        "tool",
        "mcp_server",
        "worker",
        "subagent",
        "automation",
        "launcher",
        "supervisor",
        "other_agentic_surface",
    }.issubset(contract["applies_to"])


def test_agentic_child_lifecycle_requires_shelf_life_owner_and_exact_identity() -> None:
    contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))

    assert {
        "owner_id",
        "task_or_lease_id",
        "lifetime_class",
        "command_or_executable_fingerprint",
        "shelf_life_seconds_or_expires_at",
        "expected_terminal_event",
        "stop_reason",
        "next_skill",
    }.issubset(contract["required_pre_spawn_fields"])
    assert {
        "pid",
        "process_create_time",
        "descendant_ownership",
        "heartbeat_or_bounded_observation",
    }.issubset(contract["required_post_spawn_fields"])


def test_open_ended_agentic_surface_must_stop_or_chain_immediately() -> None:
    contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    open_ended = contract["open_ended"]

    assert open_ended["allowed_without_exit_or_handoff"] is False
    assert set(open_ended["requires_one_of"]) == {
        "stop_reason_and_terminal_acceptance",
        "immediate_next_skill_handoff",
    }
    assert {
        "owner_id",
        "task_or_lease_id",
        "next_skill",
        "remaining_deadline",
        "privacy_boundary",
        "evidence_lineage",
    }.issubset(open_ended["handoff_required_fields"])


def test_terminal_sequence_requires_reap_listener_release_and_receipt() -> None:
    contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    sequence = contract["terminal_sequence"]

    assert sequence.index("bounded_wait") < sequence.index("escalate_if_needed")
    assert sequence.index("escalate_if_needed") < sequence.index("verify_exact_tree_reaped")
    assert sequence.index("verify_exact_tree_reaped") < sequence.index("verify_listener_released_if_applicable")
    assert sequence[-1] == "persist_terminal_receipt"
    assert contract["failure_rules"]["process_name_or_port_only_cleanup"] == "forbidden"



def test_native_runtime_lease_materializes_the_machine_contract(tmp_path: Path) -> None:
    contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    lease_path = tmp_path / "lease.json"
    spec = ensure_nullclaw_agent.launch_spec(
        "127.0.0.1",
        17665,
        lease_path=lease_path,
    )
    lease = ensure_nullclaw_agent.build_pending_lease(
        "127.0.0.1",
        17665,
        lease_path=lease_path,
        owner_id="task-1",
        spec=spec,
        start_mode="detached_python",
    )
    lease.update({"pid": 1234, "process_create_time": 100.0})

    assert set(contract["required_pre_spawn_fields"]).issubset(lease)
    assert set(contract["required_post_spawn_fields"]).issubset(lease)
    assert lease["stop_reason"]
    assert lease["expected_terminal_event"] == "child-terminal"
    assert lease["next_skill"] == ""
