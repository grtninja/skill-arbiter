from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
UI_ROOT = ROOT / "apps" / "nullclaw-desktop" / "ui"


def test_capability_pack_surface_is_operator_visible() -> None:
    html = (UI_ROOT / "index.html").read_text(encoding="utf-8")
    runtime = (UI_ROOT / "modules" / "app_runtime.js").read_text(encoding="utf-8")
    view = (UI_ROOT / "modules" / "capability_pack_view.js").read_text(encoding="utf-8")

    assert 'href="#capability-packs"' in html
    assert 'id="capability-packs"' in html
    assert 'id="capability-pack-feed"' in html
    assert 'api("/v1/capability-packs")' in runtime
    assert "renderCapabilityPacks(payload)" in runtime
    assert "task-scoped execution leases" in html
    assert "Templates loaded" in view
