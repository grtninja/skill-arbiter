---
name: starframe-quest-trust-layer-evolution
description: Execute the trust layer evolution quest: schema/library change, validate, DDC pilot proof.
---

# Trust Layer Evolution Quest

## Workflow

Execute the master execution loop — receive task > plan > set goal > entry skill > chain > fail closed/complete > recheck > repeat — against the checkpoints in `plugins/quest-chains/trust-layer-evolution/1.0.0/chain.json`.

1. Read `chain.json`. It is the immutable upstream evidence source: never edit the chain in place. A changed chain ships as a new versioned directory, never a mutation of `1.0.0`.
2. Walk the checkpoints in order. Each checkpoint names its master-loop stage and the skill slots to invoke. Invoke the slots by name; only the 13 recognized slots are chainable here.
3. Record evidence per checkpoint exactly as the `evidence` field demands (change diff, validation verdict, pilot integration proof, policy verdict, telemetry, handoff).
4. At the chain stage, land a trust-layer change (GuardianTrace, MetaRanker, policy schemas, or M8 glue), validate that GuardianTrace and MetaRanker contracts stay intact, then prove the change end-to-end through a live MeshGPT DDC pilot node exercising the changed trust layer, with the policy-gate verdict and telemetry on record.
5. Fail closed on any contract break: the change is held back and never shipped. Never treat a change as truth without the pilot proof.
6. The recheck stage IS the critic: it verifies the run against the chain's completion criteria and records a critic verdict with evidence. A quest completes ONLY when the plugin's skill chain runs to the `complete` terminal state and the critic passes. Fail-closed is a valid loop terminal but NOT a completion — it routes to retry, not to XP. No XP accrues on fail-closed. All checkpoint statuses are one of: pending, done, failed, skipped.

## Fail-closed rules

- No trust-layer change is considered landed without the DDC pilot integration proof.
- A broken contract fails closed with the break named; the pilot does not run on a known-broken contract.
- Completion requires every completion_criteria item in `chain.json` to be verifiable from recorded evidence.

## Boundaries

- GuardianTrace stays the trust pair's protection surface and MetaRanker its interpretation surface; the chain never runs GuardianTrace standalone.
- No credential material, no outward sends. Evidence stays operator-local.
- New Skill Unlocked: starframe-quest-trust-layer-evolution
- starframe-quest-trust-layer-evolution Leveled up to 1
