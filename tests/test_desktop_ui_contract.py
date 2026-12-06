from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
import re
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
UI_ROOT = REPO_ROOT / "apps" / "nullclaw-desktop" / "ui"
INDEX = UI_ROOT / "index.html"
STYLES = UI_ROOT / "styles.css"


class _UiParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: list[str] = []
        self.fragment_links: list[str] = []
        self.start_tags: list[tuple[str, dict[str, str]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_map = {name: value or "" for name, value in attrs}
        self.start_tags.append((tag, attrs_map))
        element_id = attrs_map.get("id")
        if element_id:
            self.ids.append(element_id)
        href = attrs_map.get("href", "")
        if tag == "a" and href.startswith("#"):
            self.fragment_links.append(href[1:])


class DesktopUiContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.index_text = INDEX.read_text(encoding="utf-8")
        cls.styles_text = STYLES.read_text(encoding="utf-8")
        cls.parser = _UiParser()
        cls.parser.feed(cls.index_text)

    def test_major_mx3_shell_has_stable_surface_anchors(self) -> None:
        required_anchors = {
            "startup-flow",
            "critical-queue",
            "active-finding",
            "mitigation-workflow",
            "operator-actions",
            "inventory-summary",
            "sources-evidence",
            "incidents-evidence",
            "runtime-health",
        }
        self.assertTrue(required_anchors.issubset(set(self.parser.ids)))
        self.assertIn('data-mx3-shell="v2"', self.index_text)
        self.assertIn('data-mx3-layout="control-center"', self.index_text)
        for marker in ("mx3-shell-grid", "mx3-sidebar", "mx3-workspace", "mx3-workspace-head"):
            self.assertIn(marker, self.index_text)
            self.assertIn(f".{marker}", self.styles_text)

    def test_nav_fragment_links_resolve_and_ids_are_unique(self) -> None:
        self.assertEqual(
            sorted({value for value in self.parser.ids if self.parser.ids.count(value) > 1}),
            [],
        )
        missing = sorted(set(self.parser.fragment_links) - set(self.parser.ids))
        self.assertEqual(missing, [])

    def test_every_js_get_element_by_id_target_stays_in_dom(self) -> None:
        js_text = "\n".join(path.read_text(encoding="utf-8") for path in UI_ROOT.glob("**/*.js"))
        js_ids = set(re.findall(r"getElementById\([\"']([^\"']+)[\"']\)", js_text))
        self.assertGreater(len(js_ids), 10)
        self.assertTrue(js_ids.issubset(set(self.parser.ids)), sorted(js_ids - set(self.parser.ids)))

    def test_embodiment_gate_is_explicitly_unavailable(self) -> None:
        gate_match = re.search(
            r'<section[^>]+id="embodiment-gate"[^>]*>(.*?)</section>',
            self.index_text,
            flags=re.DOTALL,
        )
        self.assertIsNotNone(gate_match)
        gate = gate_match.group(0).lower()
        self.assertIn('data-state="unavailable"', gate)
        self.assertIn("no pose", gate)
        self.assertIn("action is executable", gate)
        self.assertIn("live reactive avatar proof", gate)
        self.assertIn("next action", gate)
        # The shell must not present an embodiment control as an executable action.
        self.assertNotRegex(gate, r'<button\\b')

    def test_evidence_and_status_rail_are_marked_for_visual_contract(self) -> None:
        for marker in (
            "mx3-status-led",
            "mx3-nav-status",
            "mx3-evidence-panel",
            "mx3-surface-sources",
            "mx3-surface-incidents",
            "mx3-surface-runtime",
            "mx3-unavailable-card",
        ):
            self.assertIn(marker, self.index_text)
            self.assertIn(marker, self.styles_text)
        self.assertIn("No inferred readiness", self.index_text)

    def test_backend_failure_state_is_a_declared_accessible_surface(self) -> None:
        state_match = re.search(
            r'<p[^>]+id="skill-arbiter-backend-state"[^>]*>(.*?)</p>',
            self.index_text,
            flags=re.DOTALL,
        )
        self.assertIsNotNone(state_match)
        state = state_match.group(0)
        self.assertIn('role="status"', state)
        self.assertIn('data-status="starting"', state)
        self.assertIn("Actions remain gated", state)
        self.assertIn(".mx3-backend-state[data-status=\"ready\"]", self.styles_text)
        self.assertIn(".mx3-backend-state[data-status=\"degraded\"]", self.styles_text)

    def test_backend_bridge_binds_the_declared_state_surface(self) -> None:
        app = (UI_ROOT / "app.js").read_text(encoding="utf-8")
        main = (REPO_ROOT / "apps" / "nullclaw-desktop" / "electron" / "main.cjs").read_text(encoding="utf-8")
        self.assertIn("document.getElementById('skill-arbiter-backend-state')", app)
        self.assertIn("bridge.onStatus?.(paint)", app)
        self.assertIn("bridge.getStatus().then(paint)", app)
        self.assertIn("webContents.send('skill-arbiter-backend-status'", main)
        self.assertNotIn("banner.style.cssText", app)

    def test_model_selection_and_route_are_explicit(self) -> None:
        self.assertIn('id="model-chip"', self.index_text)
        self.assertIn("Advisor: model selection required", self.index_text)
        self.assertIn('id="advisor-route-chip"', self.index_text)
        self.assertIn("LM Studio :1234/v1", self.index_text)
        self.assertIn("Guarded / operator-selected", self.index_text)
        runtime = (UI_ROOT / "modules" / "app_runtime.js").read_text(encoding="utf-8")
        self.assertIn("LM Studio is reachable", runtime)
        self.assertIn('http://127.0.0.1:1234/v1', runtime)
        self.assertNotIn('/v1/native', runtime)
        self.assertIn("Local advisor unavailable", runtime)
        self.assertNotIn("Local Qwen advisor unavailable", runtime)
        self.assertIn("model selection required", runtime)

    def test_candidate_summary_names_deployment_state(self) -> None:
        self.assertIn("Uninstalled Candidates", self.index_text)
        self.assertNotIn(">Candidate Only<", self.index_text)

    def test_inventory_filter_controls_are_wired_to_the_rendered_rows(self) -> None:
        runtime = (UI_ROOT / "modules" / "app_runtime.js").read_text(encoding="utf-8")
        self.assertIn('id="inventory-search"', self.index_text)
        self.assertIn('id="clear-inventory-search"', self.index_text)
        self.assertIn("export function bindInventorySearch()", runtime)
        self.assertIn('input.addEventListener("input"', runtime)
        self.assertIn('clear.addEventListener("click"', runtime)
        self.assertIn('state.inventoryQuery = String(event.target?.value || "").trim()', runtime)
        self.assertIn('state.inventoryQuery = ""', runtime)
        self.assertIn("input.focus()", runtime)
        self.assertIn("bindInventorySearch();", runtime)

    def test_privacy_panel_prefers_actionable_findings_over_raw_receipts(self) -> None:
        runtime = (UI_ROOT / "modules" / "app_runtime.js").read_text(encoding="utf-8")
        for marker in (
            'id="privacy-summary"',
            'id="privacy-guidance"',
            'id="privacy-findings-list"',
            'id="privacy-evidence-details"',
        ):
            self.assertIn(marker, self.index_text)
        self.assertIn("function renderSelfCheckSummary(payload)", runtime)
        self.assertIn("findings.slice(0, 24)", runtime)
        self.assertIn("renderSelfCheckSummary(payload);", runtime)
        self.assertIn("Review bounded check evidence", self.index_text)

    def test_runtime_dfp_value_and_telemetry_labels_remain_visible(self) -> None:
        """Long DFP evidence must wrap instead of disappearing behind an ellipsis."""
        for element_id in (
            "stack-runtime-status",
            "stack-runtime-mode",
            "stack-runtime-feeder",
            "stack-runtime-seq",
            "stack-runtime-seq-path",
        ):
            self.assertIn(f'id="{element_id}"', self.index_text)
        for label in (
            "Stack health",
            "MX3 mode",
            "Feeder",
            "Active sequence",
            "DFP path",
        ):
            self.assertIn(f">{label}</span>", self.index_text)
        self.assertIn(".runtime-kv #stack-runtime-seq-path", self.styles_text)
        self.assertIn("overflow-wrap: anywhere", self.styles_text)
        self.assertIn("white-space: normal", self.styles_text)


if __name__ == "__main__":
    unittest.main()
