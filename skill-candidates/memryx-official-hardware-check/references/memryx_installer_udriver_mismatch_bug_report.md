# Bug Report: Windows installer leaves stale `udriver.dll` in `System32`, causing false MX3 hardware check failure

## Summary
On Windows, after running the official installer and rebooting, the official hardware check (`acclBench --hello`) can fail even when the MX3 device is present in Device Manager and firmware is current.

Observed root cause: a stale `C:\Windows\System32\udriver.dll` remained on disk and shadowed the newer installer payload DLL at runtime. This caused `MxaManagerSvc` startup failure and `acclBench --hello` to report zero chips.

## Environment
- OS: Windows (x64)
- Device: MX3 module detected in Device Manager (`MemryX AI Accelerator`)
- Driver version shown in Device Manager: `1.1.3.2` (dated `12/29/2025`)
- Service: `MxaManagerSvc`

## Reproduction
1. Install using the official Windows installer (`MemryXInstaller.exe`) and reboot.
2. Verify device is visible in Device Manager.
3. Run:
   - `C:\Program Files\MemryX\acclBench\acclBench.exe --hello`
4. Observe failure state:
   - connection / manager errors
   - chip count reported as `0`
   - service may be stopped (`MxaManagerSvc` exit code `1067`)

## Observed failure signals
- `MxaManagerSvc` was not running.
- `acclBench --hello` showed manager/connect errors and invalid chip/group count.
- `memx_get_feature(group=0, chip=0, opcode=18)` failed when default DLL search resolved to stale System32 copy.

## File evidence (SHA-256)
### Before fix (stale DLL)
- `C:\Windows\System32\udriver.dll` (backup captured):
  - SHA-256: `D15AC3D7A66A2E3FEA061C875D769A1A822A7FF434DCC7CE4A960DAA8FFFCFAA`
  - Version: `2.11.0.2`
  - MTime: `2025-09-22T07:04:56-04:00`

### Official payload / expected newer DLL
- `C:\MemryX_official_extract\lib\udriver.dll`:
  - SHA-256: `E4CD4480A88B73B7306584756DBD73068399664A9D670134B87A83BF9757D03B`
  - Version: `2.11.0.2`
  - MTime: `2026-01-09T03:10:14-05:00`

### After manual sync fix
- `C:\Program Files\MemryX\lib\udriver.dll`:
  - SHA-256: `E4CD4480A88B73B7306584756DBD73068399664A9D670134B87A83BF9757D03B`
- `C:\Windows\System32\udriver.dll`:
  - SHA-256: `E4CD4480A88B73B7306584756DBD73068399664A9D670134B87A83BF9757D03B`

## Recovery / workaround used
1. Stop `MxaManagerSvc`.
2. Replace stale copies with official payload DLL:
   - `C:\Program Files\MemryX\lib\udriver.dll`
   - `C:\Windows\System32\udriver.dll`
3. Ensure `EventLog` is running.
4. Start `MxaManagerSvc`.
5. Re-run `acclBench --hello`.

## Result after workaround
- `MxaManagerSvc`: `Running`
- `memx_get_feature(group=0, chip=0, opcode=18)`: status `0`
- `acclBench --hello`: PASS, device row present with non-zero chips (`Chip Count = 4`)

## Expected behavior
Official installer should not leave a stale `udriver.dll` in a higher-precedence path that can shadow the installed runtime DLLs. A fresh install + reboot should produce a passing `acclBench --hello` without manual DLL replacement.

## Suggested fixes
1. During install/upgrade, detect and remediate stale `C:\Windows\System32\udriver.dll` when hash/version differs from payload.
2. Add a post-install validation step that runs:
   - service start check (`MxaManagerSvc`)
   - `acclBench --hello`
3. If mismatch is detected, emit a clear remediation message and optionally auto-repair.
