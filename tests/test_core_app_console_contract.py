from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
UI_ROOT = ROOT / "apps" / "nullclaw-desktop" / "ui"
ELECTRON_ROOT = ROOT / "apps" / "nullclaw-desktop" / "electron"


def test_core_app_evidence_is_visible_in_existing_refresh_path() -> None:
    html = (UI_ROOT / "index.html").read_text(encoding="utf-8")
    runtime = (UI_ROOT / "modules" / "app_runtime.js").read_text(encoding="utf-8")
    view = (UI_ROOT / "modules" / "runtime_view.js").read_text(encoding="utf-8")

    assert 'href="#core-app-evidence"' in html
    assert 'id="core-app-evidence"' in html
    assert 'id="core-evidence-checkpoint"' in html
    assert 'id="core-evidence-provenance"' in html
    assert 'id="core-evidence-sources"' in html
    assert 'api("/v1/core-app/evidence")' in runtime
    assert "void scheduleCoreAppEvidenceRefresh()" in runtime
    assert "if (coreEvidenceRefreshInFlight)" in runtime
    assert "return coreEvidenceRefreshInFlight;" in runtime
    assert "renderCoreAppEvidence(payload)" in runtime
    assert "Current operator selection:" in view
    assert 'scheduleRefresh("core' not in runtime
    assert 'setInterval("core' not in runtime


def test_owner_checkpoint_is_trusted_atomic_and_published_on_startup() -> None:
    main = (ELECTRON_ROOT / "main.cjs").read_text(encoding="utf-8")
    preload = (ELECTRON_ROOT / "preload.cjs").read_text(encoding="utf-8")
    checkpoint = (ELECTRON_ROOT / "core_checkpoint.cjs").read_text(encoding="utf-8")

    assert "skill-arbiter-console-checkpoint/v1" in main
    assert "security-console-checkpoint.json" in main
    assert "fs.writeFileSync(temporaryPath" in checkpoint
    assert "fs.renameSync(temporaryPath, targetPath)" in checkpoint
    assert "flag: 'wx'" in checkpoint
    assert "isTrustedRendererUrl(senderUrl, UI_INDEX)" in main
    assert "ipcMain.handle('skill-arbiter-core-checkpoint'" in main
    assert "publishConsoleCheckpoint('ready-to-show')" in main
    assert "publishConsoleCheckpoint('did-finish-load')" in main
    assert "publishConsoleCheckpoint('core-evidence-refresh', payload)" in main
    assert "publishCoreCheckpoint" in preload
    assert "SKILL_ARBITER_AGENT_TOKEN" not in main[
        main.index("function publishConsoleCheckpoint"):main.index("function randomUrlToken")
    ]


def test_checkpoint_publication_does_not_move_or_restart_visible_app() -> None:
    main = (ELECTRON_ROOT / "main.cjs").read_text(encoding="utf-8")
    checkpoint_function = main[
        main.index("function publishConsoleCheckpoint"):main.index("function randomUrlToken")
    ]

    assert ".setBounds(" not in checkpoint_function
    assert ".setPosition(" not in checkpoint_function
    assert ".maximize(" not in checkpoint_function
    assert ".close(" not in checkpoint_function
    assert "ensureBackend(" not in checkpoint_function
    assert "spawn(" not in checkpoint_function
    assert "mainWindow.getBounds()" in checkpoint_function


def test_startup_failure_uses_text_content_not_html_injection() -> None:
    main = (ELECTRON_ROOT / "main.cjs").read_text(encoding="utf-8")
    failure_function = main[
        main.index("function showStartupFailure"):main.index("function createWindow")
    ]

    assert "pre.textContent" in failure_function
    assert "document.body.replaceChildren(pre)" in failure_function
    assert "innerHTML" not in failure_function
