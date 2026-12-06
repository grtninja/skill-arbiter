# Skill Arbiter Doc Sync Packet Template

## Sync scope

- Directive timestamp:
- Owning expert thread:
- Changed candidate/skill/doc/dashboard surface:
- Reason this sync is needed:

## Authority and evidence

| Source | Evidence class | Path or command | Note |
| --- | --- | --- | --- |
| Eddie directive | confirmed |  |  |
| Repo AGENTS/MEMORY | confirmed/supporting |  |  |
| Audit artifact | confirmed/supporting |  |  |
| Dashboard/restore note | confirmed/supporting |  |  |

## Validation bundle

| Gate | Artifact | Result |
| --- | --- | --- |
| Local-compute blocker audit |  |  |
| Skill audit |  |  |
| Request-neutering audit |  |  |
| Privacy check |  |  |
| Focused tests |  |  |
| Dashboard validation |  |  |
| Artifact hygiene |  |  |
| Stale-process sweep |  |  |

## Admit / guard / block table

| Surface | Verdict | Guard or block condition |
| --- | --- | --- |
| Candidate skill docs | admit | candidate-first, validation-backed |
| Installed skills | guarded | backup/diff and explicit scope required |
| MetaHarness dashboard | admit | update source generator and generated output together |
| Restore note | admit | append-only, no private data spill |
| Public output/push/auth/live config | block | explicit Eddie approval required |

## Handoff

- Non-actions:
- Next safe step:
- Rollback path:
