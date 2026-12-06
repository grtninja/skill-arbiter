---
name: starframe-quest-gpu-foundry-characterization
description: Execute the GPU foundry characterization quest: stable-identity inventory, read-only controls, real-workload benchmarks, golden-sample evidence, controlled tuning with rollback.
---

# GPU Foundry Characterization Quest

## Workflow

Execute the master execution loop — receive task > plan > set goal > entry skill > chain > fail closed/complete > recheck > repeat — against the checkpoints in `plugins/quest-chains/gpu-foundry-characterization/1.0.0/chain.json`.

1. Read `chain.json`. It is the immutable upstream evidence source: never edit the chain in place. A changed chain ships as a new versioned directory, never a mutation of `1.0.0`.
2. Walk the checkpoints in order. Each checkpoint names its master-loop stage and the skill slots to invoke. Invoke the slots by name; only the 13 recognized slots are chainable here.
3. Record evidence per checkpoint exactly as the `evidence` field demands (stable-identity inventory, read-only control inventory, benchmark records, golden-sample report, authorization plus restoration receipts).
4. At the chain stage: benchmark real local inference workloads against the loopback endpoints; mint the deterministic HTML + JSON golden-sample report; apply tuning only under the three-part operator authorization record, and capture restoration receipts so every change rolls back.
5. Fail closed on any gate failure: never flash VBIOS, never patch drivers, never install kernel components, never claim stability from a single benchmark. A fail-closed run routes to retry — it is a valid loop terminal but not a completion, and no XP accrues.
6. The recheck stage is **the critic**: verify the run against every completion criterion in `chain.json` and record the critic verdict with evidence. A quest completes only when the skill chain reaches the `complete` terminal state with an acceptable critic pass. Fail-closed routes to retry with no XP.
7. All checkpoint statuses are one of: pending, done, failed, skipped.

## Fail-closed rules

- No control is applied before it is inventoried read-only and authorized in three parts.
- One clean benchmark never proves an offset stable; hidden or guessed ceilings are rejected.
- Completion requires the `complete` terminal state, an acceptable critic pass against every check, and every completion_criteria item verifiable from recorded evidence.

## Boundaries

- Windows-first, local-first: enumeration, telemetry, and tuning stay on the operator's own hardware.
- Private-first: evidence stays operator-local; no private paths or raw telemetry leak into artifacts.
- Evidence stays operator-local. No credential material, no personal-life context pulled into repo-owned artifacts — fail closed and leave it out.
- New Skill Unlocked: starframe-quest-gpu-foundry-characterization
- starframe-quest-gpu-foundry-characterization Leveled up to 1
