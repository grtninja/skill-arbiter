# Foreground Game Headroom Admission Packet

## Active contract

- Workload:
- Start time:
- Protected ports / GPU workers:
- Keep-unloaded orders (for example `2338` / `2337`):
- Explicitly banned actions:
- Allowed low-load actions:
- Foreground-safe command route: WSL-native / hidden-guarded / deferred

## Route decision

| Lane | Verdict | Evidence | Next action |
| --- | --- | --- | --- |
| Static/candidate patch | admit/guard/block |  |  |
| Narrow audit/test | admit/guard/block |  |  |
| Local model/GPU worker | admit/guard/block/defer |  |  |
| Keep-unloaded GPU/model lane | guard/block/defer |  |  |
| PC Control worker | admit/guard/block/defer |  |  |
| Third-party reference repo | admit/guard/block/defer |  |  |
| Public/auth/visible app action | admit/guard/block |  |  |
| Raw Windows console helper | admit/guard/block/defer |  |  |
| Hidden/no-window guarded helper | admit/guard/block/defer |  |  |

## Non-actions

- No public output:
- No auth flow:
- No high-load model/media start:
- No foreground focus stealing:
- No protected port reload:
- No keep-unloaded GPU/model lane reload:
- No process kill:
- No visible Windows console helper flash:

## Verdict

- GuardianTrace evidence:
- MetaRanker status:
- Final verdict:
