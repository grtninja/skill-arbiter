# Notes

## Known Failure Mode
- Symptom: `acclBench --hello` shows connection refused / invalid chip count while device appears in Device Manager.
- Typical service state: `MxaManagerSvc` exits with code `1067`.
- Common cause: stale `C:\Windows\System32\udriver.dll` shadows newer runtime DLLs.

## Practical Check
1. Compare SHA-256 for:
- `C:\MemryX_official_extract\lib\udriver.dll`
- `C:\Program Files\MemryX\lib\udriver.dll`
- `C:\Windows\System32\udriver.dll`
2. If System32 differs from official payload, sync it from official installer output.
3. Restart/start `MxaManagerSvc`.
4. Re-run `acclBench --hello`.

## Success Criteria
- Service is `Running`.
- `acclBench --hello` returns a row with non-zero chip count.
- Probe status for `memx_get_feature(group=0, chip=0, opcode=18)` is `0`.
