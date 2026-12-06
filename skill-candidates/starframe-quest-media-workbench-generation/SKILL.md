---
name: starframe-quest-media-workbench-generation
description: Execute the Media Workbench Generation quest chain — prompt to staged, lineage-bound local media output.
---

# Starframe Quest: Media Workbench Generation

This skill is a **candidate**. It must be audited and admitted before it is treated as a default chain step.

## Contract source of truth

The immutable upstream evidence for this quest is:

- `plugins/quest-chains/media-workbench-generation/1.0.0/chain.json`

Never edit the chain in place. A changed quest ships as a new chain version (new `1.0.0`-style directory), never a silent in-place mutation. The chain file is read-only at runtime; the runtime writes status (`pending`/`done`/`failed`/`skipped`) against checkpoint IDs, never into the file.

## Workflow

Run the master loop in stage order, one checkpoint at a time:

1. **receive_task** (`receive-brief`): receive the operator brief through `skill-hub`. Preserve the prompt bytes exactly.
2. **plan** (`plan-generation-lane`): select the generation lane (ComfyUI, Krea2, or AMUSE) and GPU placement with `skill-hub` and `multitask-orchestrator`. Record the lease plan.
3. **set_goal** (`set-generation-goal`): set the staged-output goal with `skill-hub` and `request-loopback-resume`. Name the approved output root up front.
4. **entry_skill** (`enter-media-workbench`): prove the `:9040` worker is ready and record the selected model route and provider identity.
5. **chain** (`submit-generation-job`): submit through `skill-common-sense-engineering` (sanity gate) and `usage-watcher` (usage gate). Keep the job receipt.
6. **chain** (`identity-preserve-check`): run the Krea2 single-subject face-preservation check with `session-logs` (history recall) and `skill-auditor`. A second subject in the frame fails the checkpoint.
7. **fail_closed_or_complete** (`visual-qc-stage`): visual QC via `skill-enforcer` and `skill-trust-ledger`. Stage only on explicit accept; QC failure means the checkpoint is `failed` and nothing stages.
8. **recheck — the critic** (`recheck-lineage`): the critic verifies the run against the chain's completion criteria with `skill-auditor` and `request-loopback-resume`. It records a verdict with evidence. Completion requires a FULL PLUGIN PROGRESSION to the `complete` terminal state AND an acceptable critic pass: fail-closed is a valid loop terminal but NOT a completion — it routes to retry, and no XP accrues on fail-closed. XP accrues only on an acceptable critic pass.
9. **repeat** (`continue-loop`): loop back through `skill-hub` with open work carried forward.

Checkpoint statuses the runtime expects: `pending`, `done`, `failed`, `skipped`.

## Fail-closed rules

- A failed identity-preservation check fails the checkpoint; it never proceeds to staging.
- A failed QC verdict never produces a staged output.
- Lanes are modular: a down ComfyUI lane does not get papered over by pretending the stack is healthy. Each lane validates independently.
- Remote upload or execution requires the operator's exact source, destination, payload, provider, privacy class, and receipt contract.

## Boundaries

- Local-only media work. The private media library is indexed metadata-only and never written back into.
- No remote transfer unless explicitly requested with a full receipt contract.
- Do not push commits or merge; this skill prepares work, it does not ship it.
- Test and packaging steps route through `skill-auditor` and `skill-arbiter-lockdown-admission`.

## Final gate: user acceptance + evidence capture

The critic's pass is necessary but not sufficient — this chain's output is visual. The quest completes on Eddie's visual sign-off with the screenshot captured. No screenshot + no explicit sign-off = no completion, no XP; the chain loops back through skill-hub.
