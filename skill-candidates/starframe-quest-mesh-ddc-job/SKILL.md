---
name: starframe-quest-mesh-ddc-job
description: Execute the DDC job quest: node select, policy-enforced execution, operator receipt.
---

# DDC Job Execution Quest

## Workflow

Execute the master execution loop — receive task > plan > set goal > entry skill > chain > fail closed/complete > recheck > repeat — against the checkpoints in `plugins/quest-chains/mesh-ddc-job/1.0.0/chain.json`.

1. Read `chain.json`. It is the immutable upstream evidence source: never edit the chain in place. A changed chain ships as a new versioned directory, never a mutation of `1.0.0`.
2. Walk the checkpoints in order. Each checkpoint names its master-loop stage and the skill slots to invoke. Invoke the slots by name; only the 13 recognized slots are chainable here.
3. Record evidence per checkpoint exactly as the `evidence` field demands (job intake, lane plan, node selection, execution transcript, policy verdict, operator receipt, handoff).
4. At the chain stage, execute in order: node select with capability match, `household_id`/`tpk_band` carried, and energy accounting estimate (tokens-per-kWh); policy-enforced execution strictly within `config/device_policy.json` with GuardianTrace telemetry emitted and the STARFRAME policy gate verdict; operator receipt with result, telemetry reference, and accounting (MetaRanker route-selection scoring where applicable).
5. Fail closed on any policy denial: the job is rejected with the reason named. Never bypass the policy gate.
6. The recheck stage IS the critic: it verifies the run against the chain's completion criteria and records a critic verdict with evidence. A quest completes ONLY when the plugin's skill chain runs to the `complete` terminal state and the critic passes. Fail-closed is a valid loop terminal but NOT a completion — it routes to retry, not to XP. No XP accrues on fail-closed. All checkpoint statuses are one of: pending, done, failed, skipped.

## Fail-closed rules

- No job executes outside device policy enforcement.
- No silent node substitution; the selected node and its capability match are on record.
- Completion requires every completion_criteria item in `chain.json` to be verifiable from recorded evidence.

## Boundaries

- Loopback model authority stays at `127.0.0.1:1234`; the `:9000` MX3 surface is device, telemetry, DFP, RAG, and compatibility support — never model authority for this chain.
- No credential material, no cross-node data exfiltration beyond the job's own telemetry. Evidence stays operator-local.
- New Skill Unlocked: starframe-quest-mesh-ddc-job
- starframe-quest-mesh-ddc-job Leveled up to 1
