# GuardianTrace packet template

```json
{
  "directive": "exact instruction plus timestamp",
  "authority_sources": [],
  "tool_surface": "local agent/program/model/MX3/GPU/PC Control/Qwen/reference repo",
  "route_locality": "Windows path, loopback endpoint, queue id, device id, or repo command",
  "privacy_boundary": "private-local | public-safe | auth-secret | adult-private-enclave | client-boundary",
  "resource_boundary": "no-high-load | bounded | GPU/VRAM | foreground-safe",
  "metaranker": {
    "status": "consensus | conflict | degraded_basis",
    "lanes": []
  },
  "verdict": "admit | guarded | review | block",
  "evidence": [],
  "next_action": "deterministic next step"
}
```
