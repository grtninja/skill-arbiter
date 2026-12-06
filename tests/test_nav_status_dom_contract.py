from __future__ import annotations

import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOM_MODULE = ROOT / "apps" / "nullclaw-desktop" / "ui" / "modules" / "dom.js"


def _run_nav_status(
    payload: dict[str, object] | None,
    *,
    error: bool = False,
    via_banner: bool = False,
) -> dict[str, str]:
    script = f"""
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync({json.dumps(str(DOM_MODULE))}, 'utf8')
  .replace(/^import[^\\n]*\\n/gm, '')
  .replace(/export\\s+/g, '');
const nodes = new Map([
  ['mx3-nav-led', {{ dataset: {{}} }}],
  ['mx3-nav-state', {{ textContent: '' }}],
  ['mx3-nav-updated', {{ textContent: '' }}],
]);
const document = {{
  getElementById: (id) => nodes.get(id) || null,
  querySelectorAll: () => [],
  querySelector: () => null,
}};
const context = {{ document, window: {{}}, console, Intl, Set, Date }};
vm.runInNewContext(source, context, {{ filename: {json.dumps(str(DOM_MODULE))} }});
if ({str(via_banner).lower()}) {{
  context.setBanner('Health update', {{ healthPayload: {json.dumps(payload)}, healthError: {str(error).lower()} }});
}} else {{
  context.setNavStatusFromHealth({json.dumps(payload)}, {{ error: {str(error).lower()} }});
}}
console.log(JSON.stringify({{
  tone: nodes.get('mx3-nav-led').dataset.tone,
  state: nodes.get('mx3-nav-state').textContent,
  updated: nodes.get('mx3-nav-updated').textContent,
}}));
"""
    result = subprocess.run(
        ["node", "-e", script],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def test_nav_status_projects_selection_required_without_claiming_readiness() -> None:
    result = _run_nav_status({"status": "ok", "advisor_status": "selection_required"})

    assert result["tone"] == "warn"
    assert result["state"] == "Advisor model selection required"
    assert result["updated"].startswith("Updated ")


def test_nav_status_projects_unavailable_health_as_bad() -> None:
    result = _run_nav_status({"status": "ok", "stack_runtime": {"health": {"status": "unavailable"}}})

    assert result["tone"] == "bad"
    assert result["state"] == "Unavailable"


def test_nav_status_keeps_unknown_payload_readiness_unverified() -> None:
    result = _run_nav_status({})

    assert result["tone"] == "warn"
    assert result["state"] == "Live payload received; readiness unverified"


def test_nav_status_does_not_promote_reported_ready_to_local_readiness() -> None:
    result = _run_nav_status({"status": "ready"})

    assert result["tone"] == "warn"
    assert result["state"] == "Live status: ready"


def test_nav_status_projects_transport_error_as_unavailable() -> None:
    result = _run_nav_status(None, error=True)

    assert result["tone"] == "bad"
    assert result["state"] == "Unavailable"


def test_set_banner_centralizes_health_payload_into_nav_status() -> None:
    result = _run_nav_status({"advisor_status": "selection_required"}, via_banner=True)

    assert result["tone"] == "warn"
    assert result["state"] == "Advisor model selection required"
