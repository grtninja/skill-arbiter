---
name: starframe-quest-qwen-training-campaign
description: Execute the Qwen Training Campaign quest chain — dataset microbatch to eval-gated promotion on the 9041 worker.
---

# Starframe Quest: Qwen Training Campaign

This skill is a **candidate**. It must be audited and admitted before it is treated as a default chain step.

## Contract source of truth

The immutable upstream evidence for this quest is:

- `plugins/quest-chains/qwen-training-campaign/1.0.0/chain.json`

Never edit the chain in place. A changed quest ships as a new chain version (new `1.0.0`-style directory), never a silent in-place mutation. The chain file is read-only at runtime; the runtime writes status (`pending`/`done`/`failed`/`skipped`) against checkpoint IDs, never into the file.

## Workflow

Run the master loop in stage order, one checkpoint at a time:

1. **receive_task** (`receive-campaign-intent`): receive the operator's campaign intent through `skill-hub`.
2. **plan** (`plan-campaign-lineage`): fix the campaign lineage with `skill-hub` and `multitask-orchestrator` — model, tokenizer, projector, adapter revision, dataset identity and split, hardware placement.
3. **set_goal** (`set-campaign-goal`): set the pilot-first goal with `skill-hub` and `request-loopback-resume`. The 4B pilot lane is the live proving lane; the 27B destination is named but not started.
4. **entry_skill** (`enter-training-workbench`): prove the `:9041` worker is ready with queue and lifecycle state.
5. **chain** (`build-dataset-microbatch`): build the microbatch through `skill-common-sense-engineering` (sanity gate) and `session-logs` (history recall). Emit `batch_sources.json` and `batch_sources.txt`; prove split integrity.
6. **chain** (`run-finetune-batch`): run the continuation fine-tune under `usage-watcher` (usage gate) and `skill-auditor`. Keep resources bounded and checkpointed.
7. **chain** (`checkpoint-eval-replay`): replay the batch's own prompts against the freshly trained adapter with `skill-trust-ledger` and `skill-auditor`. Emit `checkpoint.eval.json`.
8. **fail_closed_or_complete** (`promotion-gate`): hold the promotion gate with `skill-enforcer` and `skill-trust-ledger`. Eval regression fails the checkpoint; nothing promotes on a failed eval.
9. **recheck — the critic** (`recheck-campaign-state`): the critic verifies the run against the chain's completion criteria with `skill-auditor` and `request-loopback-resume`. It records a verdict with evidence. Completion requires a FULL PLUGIN PROGRESSION to the `complete` terminal state AND an acceptable critic pass: fail-closed is a valid loop terminal but NOT a completion — it routes to retry, and no XP accrues on fail-closed. XP accrues only on an acceptable critic pass.
10. **repeat** (`continue-loop`): loop back through `skill-hub` with campaign state preserved.

Checkpoint statuses the runtime expects: `pending`, `done`, `failed`, `skipped`.

## Fail-closed rules

- Every saved batch writes its batch sources, trainer report, and checkpoint eval, or the checkpoint is `failed`.
- Failed dataset phases never silently roll into student continuation work.
- Promotion requires a passed checkpoint eval replay; no eval, no promotion.
- The 27B destination lane stays parked until the 4B pilot recipe is proven.

## Boundaries

- Local-only training and eval. Keep dataset preparation, teacher output, training, evaluation, and artifacts inside the authorized local boundary.
- Keep source identity, provenance, transformations, splits, hashes, and retention state attached to every record.
- Do not push commits or merge; this skill runs campaigns, it does not ship them.
- Test and packaging steps route through `skill-auditor` and `skill-arbiter-lockdown-admission`.
