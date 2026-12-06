# STARFRAME Codex Recovery Kit

Generated: `2026-05-06T19:32:14Z`

This repo participates in the STARFRAME Codex recovery contract. The
canonical implementation lives in `Starframe-PC-Control`; local repos
carry this pointer so a broken Codex chat can still find the repair lane.

## Emergency Restore

Run from Windows PowerShell:

```powershell
cd <repo-root>\Starframe-PC-Control
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\restore_codex_config.ps1 -ApplyWslExport
```

When Codex launches the restore from WSL, use the hidden guarded path:

```powershell
python .\scripts\script_timeout_reconnect_guard.py --execute --timeout-s 30 --allow-mutation --json-out evidence\script_guard.codex_restore.json -- powershell.exe -NoProfile -ExecutionPolicy Bypass -File <repo-root>\Starframe-PC-Control\scripts\restore_codex_config.ps1 -ApplyWslExport
```

Then audit through the guarded runner:

```powershell
python .\scripts\script_timeout_reconnect_guard.py --execute --timeout-s 20 --json-out evidence\codex_stack_audit.after_restore.json -- python .\scripts\audit_codex_stack_surfaces.py --json-out evidence\codex_stack_audit.after_restore.inner.json
```

Then verify unattended recovery readiness:

```powershell
python .\scripts\check_codex_automation_readiness.py --json-out evidence\codex_automation_readiness.json
```

## LOOK_HERE_IF_CODEX_BREAKS

- restore folder: `<wsl-codex-home>/LOOK_HERE_IF_CODEX_BREAKS`
- start at `README_RESTORE.md` in that folder if Codex breaks.
- chat/agent restore inputs live under `chat-agent-surfaces/` in that folder.

## Current Selected Source

- label: `repo_starframe_reference`
- role: `versioned_reference`
- path: `<wsl-starframe-pc-control-repo>/config/codex_profiles/references/starframe_codex_config_reference.toml`
- sha256: `4ef668e701080c7342f93879465f93391e068f12deae4c0b378d7c91f8c23bcc`

## Rules

- Windows config is canonical; WSL is an exported Codex runtime mirror.
- Do not reset or reload VS Code to repair config.
- Do not use broad `rg`, `rg.exe`, or drive-root search during recovery.
- Scripts that can hang or launch processes must run through the guarded runner.
- Overnight/post-update recovery must pass automation readiness first.
- Media/image lanes are separate owners; do not use this kit to restart them.
