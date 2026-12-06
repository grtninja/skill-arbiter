---
name: starframe-quest-vroid-booth-pipeline
description: Execute the VRoid BOOTH Pipeline quest chain — outfit assembly to Eddie's sale-ready verdict.
---

# Starframe Quest: VRoid BOOTH Pipeline

This skill is a **candidate**. It must be audited and admitted before it is treated as a default chain step.

## Contract source of truth

The immutable upstream evidence for this quest is:

- `plugins/quest-chains/vroid-booth-pipeline/1.0.0/chain.json`

Never edit the chain in place. A changed quest ships as a new chain version (new `1.0.0`-style directory), never a silent in-place mutation. The chain file is read-only at runtime; the runtime writes status (`pending`/`done`/`failed`/`skipped`) against checkpoint IDs, never into the file.

## Workflow

Run the master loop in stage order, one checkpoint at a time:

1. **receive_task** (`receive-outfit-intent`): receive the outfit reference/design selection through `skill-hub`.
2. **plan** (`plan-outfit-assembly`): inventory the exact saved `.vroid` with `skill-hub` and `multitask-orchestrator` — all dependent components and hidden layers. Separate original artwork from imported reference/donor material; keep unproven assets out of customer ZIPs.
3. **set_goal** (`set-outfit-goal`): set the complete-set goal with `skill-hub` and `request-loopback-resume`, naming the supporting layers.
4. **entry_skill** (`enter-vroid-mcp`): enter the VRoid MCP server. The worker uses an already-loaded local model; no hosted fallback, no automatic load/unload.
5. **chain** (`assemble-outfit-set`): assemble the candidate outfit through `skill-common-sense-engineering` (sanity gate) and `session-logs` (history recall). Structural verification must pass; the replacement assembler does not invent new garment geometry.
6. **chain** (`draft-booth-listing`): draft the English/Japanese BOOTH product with `skill-auditor` — original-asset checks, package hashes, local product/upload records.
7. **fail_closed_or_complete** (`sale-ready-verdict`): hold the sale-ready verdict with `skill-enforcer` and `skill-trust-ledger`. Eddie's explicit product decision is the only acceptance. Without it, the checkpoint is `failed` and no customer ZIP releases.
8. **recheck — the critic** (`recheck-package-lineage`): the critic verifies the run against the chain's completion criteria with `skill-auditor` and `request-loopback-resume`. It records a verdict with evidence. Completion requires a FULL PLUGIN PROGRESSION to the `complete` terminal state AND an acceptable critic pass: fail-closed is a valid loop terminal but NOT a completion — it routes to retry, and no XP accrues on fail-closed. XP accrues only on an acceptable critic pass.
9. **repeat** (`continue-loop`): loop back through `skill-hub` with open work carried forward.

Checkpoint statuses the runtime expects: `pending`, `done`, `failed`, `skipped`.

## Fail-closed rules

- Passing unit tests or a tool response never marks a package sale-ready.
- Unproven donor assets never enter a customer ZIP.
- The worker validates its selected job and executes the real MCP operation; uncertain submissions are explicit, never silent.
- Queue work stays in the shared job directory with atomic claims; two clones with independent queues do not coordinate.

## Boundaries

- Local-first. Source models and authored source layers are not modified.
- Live authenticated BOOTH shop checking and upload/save verification are operator-authorized actions, not automatic steps.
- Do not push commits or merge; this skill prepares packages, it does not ship them.
- Test and packaging steps route through `skill-auditor` and `skill-arbiter-lockdown-admission`.

## Final gate: user acceptance + evidence capture

The critic's pass is necessary but not sufficient — this chain's output is visual. The quest completes on Eddie's visual sign-off with the screenshot captured. No screenshot + no explicit sign-off = no completion, no XP; the chain loops back through skill-hub.
