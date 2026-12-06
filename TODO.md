# skill-arbiter-private TODO

Current GitHub source-disposition snapshot: **2026-10-26**.
Main ref read back at `c84763cb1e307db508e719af6a2ab0f5e4a80038`.
A merged source PR is not evidence of installed runtime acceptance.

## P0 — blockers / holds

- [ ] #66 / #80 — Retained desktop integration and renderer readiness; source review,
  conflict reconciliation, and native acceptance remain distinct.
- [ ] #68 / #79 — Automatic remediation still has unresolved behavior/review work.
  Reconcile unique fixes between the original and extracted lanes before integration.
- [ ] #81 — Quarantine baseline provenance repair; reconcile release/version overlap
  with #80 and validate the final integration before merge.
- [ ] #45 / #50 — Closed without direct merge; receipt-bound rewards / lease-expiry
  integration landed through #78. Preserve any remaining runtime acceptance separately;
  closing the original PRs alone is not completion evidence.

## P1 — active review lanes

- [ ] #69 — Native endpoint/trusted-host contract; stacked on #68 and not landed.
- [ ] #62 — Fleet-worker-dispatch candidate; unadmitted while release, private-repo
  proof, gateway tool-policy, duplicate preflight, and runtime acceptance remain open.
- [ ] #71 — Planning/tracker reconciliation; do not merge stale completion evidence.
- [ ] #76 — Native launch/backend preflight; reconcile with retained desktop #80.
- [ ] #64 — Closed without merge; native window-restoration work must be reconciled
  with #66/#80, not counted complete solely from the closed state.
- [ ] #70, #73, #75 — Open topology/router documentation lanes; preserve unique
  changes during source integration.

## P2 — remaining gaps (from the scope tracker)

- [ ] Desktop packaging: packaged binary distribution + signed distributable
  verification (Python-hosted shell works; binary incomplete).
- [ ] Multi-host federation beyond the local-first `host_id` contract.
- [ ] Deeper cross-repo runtime orchestration hooks for app bring-up / host
  succession.
- [ ] Broader machine-generated source matrix/reporting for tracked external
  catalogs (SkillHub first wave only).
- [ ] Richer Copilot/Codex instruction drift diffing (presence-level today).
- [ ] Stronger standalone operator mode for light governed-workload periods.
- [ ] Richer quest authoring helpers / template generation.
- [ ] Automated export overlay so public-mirror syncs stop depending on manual
  file selection.
- [ ] Private-instance binding + signed lease promotion through the
  runtime/control plane (runtime activation intentionally unimplemented today).
- [ ] Model-route capacity follow-ups from PR #57: bind the observation to the
  current decision task ID and selected quant with an owner-aligned producer
  contract; no authenticated production adapter/caller wired yet.


- [ ] Optional solver-backed numeric, temporal, and state-machine paradox expansion,
  only after the dependency-light detector is validated on the current fleet.

## Verified merged source work

- [x] #36 — feat: add Omni automatic capability router. Merged at `d02ac32632aa161818978555ee47bf36ed6dc703` (2026-10-02T02:47:07Z).
- [x] #38 — Automatically route skills, count the full capability chain, and broker provider login through 1Password. Merged at `1c075743181184a5a9bcd2031862cb7d3d8dd9a7` (2026-10-02T03:11:37Z).
- [x] #41 — Fix shared-host readiness and native Windows credential metadata workflow. Merged at `8583fd08bcce276ab727067e6bec7c6288eedd2e` (2026-10-02T03:18:22Z).
- [x] #47 — Policy: bind Penny private collaborator authority. Merged at `e2ebc4e825b915798876680310208fa1f42d5463` (2026-10-02T03:23:01Z).
- [x] #48 — Fix stale model authority in active candidate skills. Merged at `9befd48470a6b106445d6f80b14e9e8f21b6eb06` (2026-10-02T03:27:23Z).
- [x] #51 — P0: detect paradoxical conflicts and reject stale semantic state. Merged at `acfdc986b4ed57b2e2a37d613312765d0a07b80c` (2026-10-02T03:03:41Z).
- [x] #52 — P0: harden Codex config self-maintenance against shrinkage and softening. Merged at `abaad9ecff44bc2db2c87d69fcd6827efaf74268` (2026-10-02T02:50:05Z).
- [x] #53 — P0: add private Leadrin unified Daybreak chain overlay. Merged at `cfb15ff65a34caaed2ac8af120ac7069263bdb22` (2026-10-02T02:53:22Z).
- [x] #59 — fix: skill-game audit remediation — new PAIR skills, ranked levels, triaged candidates, quest-log fixes, quest chains. Merged at `95950b4281b054cd9c43f33dc36c57ddaf40c12f` (2026-10-02T03:38:46Z).
- [x] #61 — feat: shared skill/plugin event taxonomy, ledger, and analytics emission. Merged at `e79a2577034f7ed1bcdbf06762a4f549f13bccc4` (2026-10-02T02:56:28Z).
- [x] #63 — fix: own spawned process trees with Windows Job Objects (#31). Merged at `01f336246cf78e56c9660ae570673bc5179bceba` (2026-10-02T03:41:15Z).
- [x] #65 — docs: SCOPE_TRACKER refresh 2026-10-01. Merged at `6851debf011fe8e85e50ea69d431845c00434740` (2026-10-02T02:44:23Z).
- [x] #67 — Draft: fail closed on missing skill-audit roots. Merged at `012fb3a743966b73c5b7a877f47e18d8597281ea` (2026-10-02T03:43:39Z).
- [x] #78 — Integrate receipt-bound capability rewards and absolute lease expiry. Merged at `c84763cb1e307db508e719af6a2ab0f5e4a80038` (2026-10-20T16:38:49Z).

## Completion-% rule

Private-repository PRs must keep `docs/SCOPE_TRACKER.md` completion evidence current:
per-feature rows, rollup, machine ownership, why/when, and append-only log.
The last measured rollup is historical until revalidated; this source-status
reconciliation does not manufacture a new runtime completion percentage.
Public-mirror contributors instead report scoped impact and validation in the PR
body; they must not create or copy the excluded private tracker or host mapping.
