---
name: starframe-quest-continuity-gateway-route
description: Execute the gateway route quest: inventory sync, exact-string route resolve, compaction, recovery.
---

# Gateway Route Proof Quest

## Workflow

Execute the master execution loop — receive task > plan > set goal > entry skill > chain > fail closed/complete > recheck > repeat — against the checkpoints in `plugins/quest-chains/continuity-gateway-route/1.0.0/chain.json`.

1. Read `chain.json`. It is the immutable upstream evidence source: never edit the chain in place. A changed chain ships as a new versioned directory, never a mutation of `1.0.0`.
2. Walk the checkpoints in order. Each checkpoint names its master-loop stage and the skill slots to invoke. Invoke the slots by name; only the 13 recognized slots are chainable here.
3. Record evidence per checkpoint exactly as the `evidence` field demands (inventory diff, resolution log, compaction receipt, recovery transcript, handoff).
4. At the chain stage, prove in order: inventory sync from LM Studio's native `GET /api/v1/models` with exact keys and instance ids; route resolution by exact string only (loaded instance id, then model key with loaded copy winning, then JIT-eligible known key, then virtual route) — never fuzzy names; compaction under context pressure with a receipt; recovery where a disappeared pinned instance produces a visible 503 naming the missing instance and the explicit fallback, never a silent substitution.
5. Fail closed on any unresolved route: the degraded route is named with its explicit fallback, or the run stops. Never invent a route.
6. The recheck stage IS the critic: it verifies the run against the chain's completion criteria and records a critic verdict with evidence. A quest completes ONLY when the plugin's skill chain runs to the `complete` terminal state and the critic passes. Fail-closed is a valid loop terminal but NOT a completion — it routes to retry, not to XP. No XP accrues on fail-closed. All checkpoint statuses are one of: pending, done, failed, skipped.

## Fail-closed rules

- No fuzzy name resolution, ever. Unresolvable routes fail visibly.
- Embedding models stay out of chat completions.
- Completion requires every completion_criteria item in `chain.json` to be verifiable from recorded evidence.

## Boundaries

- Loopback-only: gateway at `127.0.0.1:19191`, LM Studio at `127.0.0.1:1234`. Port `9000` is never an SCCC bind, model route, health fallback, or plugin target.
- No model IDs guessed or invented; install and route flows never guess.
- No credential material, no outward sends. Evidence stays operator-local.
- New Skill Unlocked: starframe-quest-continuity-gateway-route
- starframe-quest-continuity-gateway-route Leveled up to 1
