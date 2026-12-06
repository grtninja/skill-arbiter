---
name: starframe-quest-pc-control-fleet-proof
description: Execute the fleet bring-up PROOF quest chain: PAIR :1234 entry, :1235+ host engines, :8890 stack health.
---

# Fleet Bring-Up PROOF Quest

## Workflow

Execute the master execution loop — receive task > plan > set goal > entry skill > chain > fail closed/complete > recheck > repeat — against the checkpoints in `plugins/quest-chains/pc-control-fleet-proof/1.0.0/chain.json`.

1. Read `chain.json`. It is the immutable upstream evidence source: never edit the chain in place. A changed chain ships as a new versioned directory, never a mutation of `1.0.0`.
2. Walk the checkpoints in order. Each checkpoint names its master-loop stage and the skill slots to invoke. Invoke the slots by name; only the 13 recognized slots are chainable here.
3. Record evidence per checkpoint exactly as the `evidence` field demands (task receipts, lane plans, probe transcripts, verdicts, handoffs).
4. At the chain stage, prove in order: PAIR proxy entry at `http://127.0.0.1:1234` answers; each rostered host's LM Studio engine on `:1235` serves its model inventory; `http://127.0.0.1:8890/v1/agent-fabric/stack/health` reports green with per-service probe states.
5. Fail closed on any failing probe: the verdict names the remediation and routes it to the port-failure-fix chain. Never substitute a silent route and never mark the chain complete on failing evidence.
6. The recheck stage IS the critic: it verifies the run against the chain's completion criteria and records a critic verdict with evidence. A quest completes ONLY when the plugin's skill chain runs to the `complete` terminal state and the critic passes. Fail-closed is a valid loop terminal but NOT a completion — it routes to retry, not to XP. No XP accrues on fail-closed. All checkpoint statuses are one of: pending, done, failed, skipped.

## Fail-closed rules

- No probe may be skipped without a recorded reason; a skipped probe is a skipped checkpoint, never a done one.
- Any remediation work belongs to port-failure-fix, not this chain; this chain proves bring-up only.
- Completion requires every completion_criteria item in `chain.json` to be verifiable from recorded evidence.

## Boundaries

- Loopback-only probes: `127.0.0.1:1234`, per-host `:1235`, `127.0.0.1:8890`.
- `:9000` is the MX3 device surface and is never a model route, fallback, or health target for this chain.
- No credential material, no host topology outside the roster, no outward sends. Evidence stays operator-local.
- New Skill Unlocked: starframe-quest-pc-control-fleet-proof
- starframe-quest-pc-control-fleet-proof Leveled up to 1
