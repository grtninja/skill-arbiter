# Subagent Local Admission Packet Template

## Worker surface

- Worker type:
- Tool/route:
- Windows path / loopback URL / queue id / device id:
- Owner lane:

## Task slice

- Bounded job:
- Allowed files/repos/endpoints:
- Stop condition:
- Expected useful output:

## Resource guard

| Guard | Value | Evidence |
| --- | --- | --- |
| Timeout |  |  |
| Concurrency |  |  |
| GPU/VRAM/RAM |  |  |
| Foreground/focus |  |  |
| Privacy boundary |  |  |

## MetaRanker / GuardianTrace

- MetaRanker status: consensus / conflict / degraded_basis / not_required
- GuardianTrace verdict: admit / guarded / review / block
- Evidence class: confirmed / supporting / degraded / conflicted / stale

## Verdict

| Verdict | Reason | Next action |
| --- | --- | --- |
| admit/guarded/review/block |  |  |

## Concrete block exceptions

- Unapproved non-local host:
- Auth/secret exposure:
- Destructive out-of-scope write:
- Foreground disruption:
- Unbounded high-load start:
- Private/public boundary spill:
- Missing hardware for hardware-backed claim:
