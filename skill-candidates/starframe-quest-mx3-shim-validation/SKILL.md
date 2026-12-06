---
name: starframe-quest-mx3-shim-validation
description: Execute the MX3 contribution proof quest: device observe, validate, prove inference contribution.
---

# MX3 Contribution Proof Quest

## Workflow

Execute the master execution loop — receive task > plan > set goal > entry skill > chain > fail closed/complete > recheck > repeat — against the checkpoints in `plugins/quest-chains/mx3-shim-validation/1.0.0/chain.json`.

1. Read `chain.json`. It is the immutable upstream evidence source: never edit the chain in place. A changed chain ships as a new versioned directory, never a mutation of `1.0.0`.
2. Walk the checkpoints in order. Each checkpoint names its master-loop stage and the skill slots to invoke. Invoke the slots by name; only the 13 recognized slots are chainable here.
3. Record evidence per checkpoint exactly as the `evidence` field demands (device observation, DFP/driver validation, useful-work receipt, telemetry, handoff).
4. At the chain stage, prove in order: MX3 device observed with stable device identity and driver/runtime/firmware state via the `http://127.0.0.1:9000` device surface; DFP inventory, validation state, load state, and model-to-DFP compatibility validated; real inference contribution proven with a useful-work receipt carrying utilization, throughput, and latency telemetry.
5. Fail closed on any device or DFP fault: the fault is named and the contribution claim is not made. Never fabricate telemetry or a receipt.
6. The recheck stage IS the critic: it verifies the run against the chain's completion criteria and records a critic verdict with evidence. A quest completes ONLY when the plugin's skill chain runs to the `complete` terminal state and the critic passes. Fail-closed is a valid loop terminal but NOT a completion — it routes to retry, not to XP. No XP accrues on fail-closed. All checkpoint statuses are one of: pending, done, failed, skipped.

## Fail-closed rules

- The `:9000` surface is device, telemetry, DFP, RAG, and compatibility support only — never a model route or fallback.
- The MXA-Manager port block `:10000-10002` is vendor-owned: observe only, never bind a replacement.
- Completion requires every completion_criteria item in `chain.json` to be verifiable from recorded evidence.

## Boundaries

- Scoped strictly to observe, validate, and prove on the MX3 hardware. No workstation-wide model routing, no cross-node scheduling, no CUDA/Vulkan/DirectML/XDNA/Radeon routing — those are out of scope for this chain.
- Each host's MX3 service reports only its local module; neither host is permanently primary.
- No credential material, no outward sends. Evidence stays operator-local.
- New Skill Unlocked: starframe-quest-mx3-shim-validation
- starframe-quest-mx3-shim-validation Leveled up to 1
