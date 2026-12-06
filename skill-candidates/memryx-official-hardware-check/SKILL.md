---
name: memryx-official-hardware-check
description: Run the official MemryX Windows hardware verification workflow and repair a known DLL mismatch that causes false hardware failure. Use when `acclBench --hello` fails, `MxaManagerSvc` exits with code 1067, or hardware appears in Device Manager but official check cannot connect to `127.0.0.1:10000`.
---

# MemryX Official Hardware Check

## Overview
Run the official Windows hardware check path end-to-end and fix the common runtime mismatch where `System32\\udriver.dll` is older than the official installer payload.

## Quick Start
From WSL/Codex environment:

```bash
scripts/run_official_hw_check.sh -ApplyFix
```

Direct Windows PowerShell run (script self-elevates):

```powershell
pwsh -File scripts/official_hw_check.ps1 -ApplyFix
```

If the installer is not in Downloads, pass it explicitly.

```powershell
pwsh -File scripts/official_hw_check.ps1 -ApplyFix -InstallerPath "C:\Users\<user>\Downloads\MemryXInstaller.exe"
```

## Workflow
1. Extract official installer payload to a temp directory.
2. Compare `udriver.dll` hashes in:
- `C:\MemryX_official_extract\lib\udriver.dll`
- `C:\Program Files\MemryX\lib\udriver.dll`
- `C:\Windows\System32\udriver.dll`
3. If `-ApplyFix` is set, back up and replace stale copies from official payload.
4. Ensure `EventLog` is running.
5. Start `MxaManagerSvc`.
6. Run official check: `C:\Program Files\MemryX\acclBench\acclBench.exe --hello`.
7. Emit JSON summary and non-zero exit on failure.

## Expected Success Signals
- `MxaManagerSvc` state is `Running`.
- `acclBench --hello` shows a device row with non-zero chip count.
- Python 3.11 MX3 shim binding probe imports `mxa` from
  `C:\Program Files\MemryX\python\mxa.cp311-win_amd64.pyd` and exposes
  `lock`, `open`, `download`, and `set_stream_enable`.
- `result.pass` or the script JSON `ok` field is `true` in JSON output.

## Interpretation Guardrails

- If `acclBench --hello` succeeds and the Python 3.11 binding probe succeeds,
  the hardware/bindings are not the blocker. Do not disable the Control Center
  feeder as a workaround; repair stale backend launcher/env state or load the
  missing model lane.
- If the live shim reports `python bindings disabled via
  MX3_ALLOW_PYTHON_BINDINGS=0` while this official probe passes, treat the live
  backend process as stale and restart it through the canonical Control Center
  launcher using the MX3 Python 3.11 compatibility interpreter.
- A low-level `udriver.dll` file is not an inference binding by itself. The
  official Python binding module and MemryX runtime entry points are the
  runtime truth for repo-managed MX3 feeder/model-load behavior.

## Troubleshooting
If `MxaManagerSvc` still fails after DLL sync:
- Pull latest service events from Application log for provider `MxaManagerSvc`.
- Confirm probe status from direct API call using default DLL search.
- Re-run with `-VerboseOutput`.

## Resources
### scripts/
- `run_official_hw_check.sh`: WSL wrapper that stages and runs the PowerShell script via `pwsh.exe`.
- `official_hw_check.ps1`: One-shot official check + repair routine.

### references/
- `notes.md`: Known failure mode and interpretation notes.
## Scope Boundary

Use this skill only for the `memryx-official-hardware-check` lane and workflow defined in this file and its references.

Do not use this skill for unrelated lanes; route those through `$skill-hub` and the most specific matching skill.

## Loopback

If this lane is unresolved, blocked, or ambiguous:

1. Capture current evidence and failure context.
2. Route back through `$skill-hub` for chain recalculation.
3. Resume only after the updated chain returns a deterministic next step.
