# skill-arbiter-private Roadmap

_Last reconciled: 2026-10-26; GitHub source state, not installed-runtime acceptance._

## Done — verified source merges

The exact merge refs are recorded in `TODO.md`. Verified merged lanes include
#36, #38, #41, #47, #48, #51, #52, #53, #59, #61, #63, #65, #67, and #78.
Main is `c84763cb1e307db508e719af6a2ab0f5e4a80038`.
The original #45/#50 and #64 PRs are closed without direct merge; that state alone
is not a runtime completion receipt.

## Next

- Reconcile #68/#79 automated-remediation unique changes and current findings.
- Finish #62 candidate admission prerequisites without dispatching live workers.
- Reconcile #80 retained desktop source, #81 quarantine provenance, and #76 native
  launch/preflight changes; validate integrated source before native acceptance.
- Land #69 only after reconciling its #68 dependency and current-main conflicts.
- Keep #71 planning evidence aligned with actual source dispositions.
- Preserve the full remaining-gap list in `TODO.md`: packaging, federation,
  cross-repo orchestration, source reporting, instruction drift, standalone mode,
  quest authoring, export automation, private-instance promotion, and route binding.

## Blocked / explicit boundaries

- #66 renderer/integration hold and installed Windows/Electron acceptance remain open.
- No public-mirror push or upstream publication without explicit owner authorization.
- No model load, worker dispatch, service restart, installer, or runtime activation
  is implied by source reconciliation or a private merge.
- Private source PRs still require qualified review and must obey branch protections.
- The historical completion percentage is not promoted by PR state alone.
