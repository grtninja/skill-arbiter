from skill_arbiter.capability_selection import (
    Capability,
    CapabilityDecision,
    CostTier,
    resolve_capability,
)


def test_available_local_capability_keeps_healthy_send_enabled() -> None:
    result = resolve_capability(
        "bounded_write",
        [
            Capability(
                "pc-control-write",
                "bounded_write",
                is_local=True,
                safe_for_operation=True,
                route_available=True,
            ),
            Capability(
                "optional-broken-plugin",
                "bounded_write",
                is_local=True,
                safe_for_operation=True,
                route_available=True,
                optional_integration=True,
                integration_healthy=False,
            ),
        ],
        send_route_healthy=True,
    )
    assert result.decision is CapabilityDecision.AVAILABLE_LOCAL_CAPABILITY
    assert result.selected_capability_id == "pc-control-write"
    assert result.send_enabled is True
    assert result.max_parallel_workers == 1


def test_candidate_requires_isolated_validation_without_disabling_send() -> None:
    result = resolve_capability(
        "local_vision_qc",
        [
            Capability(
                "qwen3-vl-candidate",
                "local_vision_qc",
                is_local=True,
                safe_for_operation=True,
                route_available=False,
                requires_candidate_validation=True,
            )
        ],
        send_route_healthy=True,
    )
    assert result.decision is CapabilityDecision.CANDIDATE_VALIDATION_NEEDED
    assert result.selected_capability_id == "qwen3-vl-candidate"
    assert result.send_enabled is True


def test_safe_local_route_can_be_explicitly_unavailable() -> None:
    result = resolve_capability(
        "audio_asr",
        [
            Capability(
                "asr-local",
                "audio_asr",
                is_local=True,
                safe_for_operation=True,
                route_available=False,
            )
        ],
        send_route_healthy=True,
    )
    assert result.decision is CapabilityDecision.UNAVAILABLE_ROUTE
    assert result.selected_capability_id is None
    assert result.send_enabled is True


def test_remote_or_unsafe_rows_do_not_become_a_local_substitute() -> None:
    result = resolve_capability(
        "media_qc",
        [
            Capability(
                "remote-media-service",
                "media_qc",
                is_local=False,
                safe_for_operation=True,
                route_available=True,
            ),
            Capability(
                "unsafe-local-script",
                "media_qc",
                is_local=True,
                safe_for_operation=False,
                route_available=True,
            ),
        ],
        send_route_healthy=True,
    )
    assert result.decision is CapabilityDecision.NO_SAFE_LOCAL_CAPABILITY
    assert result.send_enabled is True


def test_cost_tiers_do_not_expose_retired_spark_or_implicit_fanout() -> None:
    assert "spark" not in {tier.value for tier in CostTier}
    result = resolve_capability(
        "bounded_review",
        [
            Capability(
                "local-reviewer",
                "bounded_review",
                is_local=True,
                safe_for_operation=True,
                route_available=True,
                cost_tier=CostTier.LUNA_HIGH,
            )
        ],
        send_route_healthy=True,
    )
    assert result.max_parallel_workers == 1
