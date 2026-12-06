from pathlib import Path


APP_ROOT = Path(__file__).resolve().parents[1]
UI = APP_ROOT / "ui"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_operator_identity_and_action_copy_are_static() -> None:
    html = read(UI / "index.html")
    main = read(APP_ROOT / "electron" / "main.cjs")
    assert "Skill Arbiter · Local Operator Console" in html
    assert 'id="operator-console"' in html
    assert 'id="operator-refresh"' in html
    assert "does not act autonomously" in html
    assert "grtninja.SkillArbiterLocalOperatorConsole" in main
    assert "Agent attachment and fresh inventory are still required" in main
    assert "guarded actions are available" not in main


def test_operator_console_has_live_evidence_cards_and_states() -> None:
    html = read(UI / "index.html")
    for element_id in (
        "operator-console-state",
        "operator-backend-state",
        "operator-agent-state",
        "operator-services-state",
        "operator-inventory-state",
        "operator-advisor-state",
        "operator-next-action",
        "operator-last-updated",
    ):
        assert f'id="{element_id}"' in html
    assert 'data-status-card="backend"' in html
    assert 'data-status-card="inventory"' in html


def test_frontend_wires_health_inventory_events_and_fail_closed_actions() -> None:
    app = read(UI / "app.js")
    runtime = read(UI / "modules" / "app_runtime.js")
    assert "skill-arbiter:health" in app
    assert "skill-arbiter:inventory" in app
    assert "applyBackendActionGate" in app
    assert 'backendRouteReady = backendReady' in app
    assert 'liveInventoryReady = inventoryReady' in app
    assert "refreshOperatorSurface" in app
    assert 'publishOperatorEvent("health", payload)' in runtime
    assert 'publishOperatorEvent("inventory", payload)' in runtime
    assert 'publishOperatorEvent("inventory-error"' in runtime
    assert 'publishOperatorEvent("self-checks"' in runtime
    assert 'publishOperatorEvent("self-checks-error"' in runtime
    assert "let selfChecksReady = false" in app
    assert "backendRouteReady && localAgentAttached && selfChecksReady" in app
    assert 'event.detail?.passed === true' in app
    assert 'selfChecksReady = false' in app
    assert 'status: "unavailable"' in runtime
    assert 'status: "failed"' in runtime
    assert 'operatorSnapshot.inventoryError = event.detail?.message || "local agent unavailable"' in app
    assert 'window backend ${backendStatus}; inventory freshness cannot be confirmed' in app


def test_frontend_labels_lmstudio_as_the_current_advisor_route() -> None:
    html = read(UI / "index.html")
    runtime = read(UI / "modules" / "app_runtime.js")
    assert "Route: LM Studio :1234/v1 / pending" in html
    assert 'http://127.0.0.1:1234/v1' in runtime
    assert 'LM Studio ${routeText}' in runtime
    assert "/v1/native" not in runtime


def test_self_check_rerun_closes_mutation_gate_synchronously_before_request() -> None:
    app = read(UI / "app.js")
    runtime = read(UI / "modules" / "app_runtime.js")
    function_start = runtime.index("export async function runSelfChecks()")
    pending = runtime.index('publishOperatorEvent("self-checks", { passed: false, state: "pending" });', function_start)
    request = runtime.index('await api("/v1/self-checks/run", "POST", {})', function_start)
    passed = runtime.index('passed: payload.privacy_passed === true && governance.passed === true', request)
    failed = runtime.index('publishOperatorEvent("self-checks-error"', request)
    assert function_start < pending < request < passed < failed
    assert '"run-checks",' not in app[app.index("const MUTATING_ACTION_IDS"):app.index("]);", app.index("const MUTATING_ACTION_IDS"))]
