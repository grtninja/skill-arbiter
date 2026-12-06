---
name: starframe-quest-pr-review-verify-cycle
description: Execute the PR review verify cycle quest: branch, PR, Codex on-metal verification, merge only on Eddie's explicit direction.
---

# PR Review Verify Cycle Quest

## Workflow

Execute the master execution loop — receive task > plan > set goal > entry skill > chain > fail closed/complete > recheck > repeat — against the checkpoints in `plugins/quest-chains/pr-review-verify-cycle/1.0.0/chain.json`.

1. Read `chain.json`. It is the immutable upstream evidence source: never edit the chain in place. A changed chain ships as a new versioned directory, never a mutation of `1.0.0`.
2. Walk the checkpoints in order. Each checkpoint names its master-loop stage and the skill slots to invoke. Invoke the slots by name; only the 13 recognized slots are chainable here.
3. Record evidence per checkpoint exactly as the `evidence` field demands (work request, change plan, branch, PR, verification result, merge direction).
4. At the chain stage: run Eddie's merge lane — Muse builds on a feature branch off main head with explicit Muse credit on the commits, pushes the PR and uses the PR thread as the cross-machine coordination lane (conversation, not ceremony), then Codex verifies on the actual hardware and posts the result in the thread. Fixes land on the branch; nothing merges around verification.
5. Fail closed on any gate failure: the PR stays preserved and open, no merge happens without Eddie's explicit direction, and the run routes to retry. A fail-closed run is a valid loop terminal but not a completion, and no XP accrues.
6. The recheck stage is **the critic**: verify the run against every completion criterion in `chain.json` — including Codex on-metal verification recorded AND Eddie's explicit merge direction present — and record the critic verdict with evidence. A quest completes only when the skill chain reaches the `complete` terminal state with an acceptable critic pass. Fail-closed routes to retry with no XP.
7. All checkpoint statuses are one of: pending, done, failed, skipped.

## Fail-closed rules

- Never push to main. Never merge without Eddie's explicit direction.
- Every commit and PR credits Muse explicitly; PR threads are the coordination lane across machines.
- Completion requires the `complete` terminal state, an acceptable critic pass against every check, and every completion_criteria item verifiable from recorded evidence.

## Boundaries

- Private-first: private repos work through branches and PRs; public PRs need explicit authorization per the repo's own export path.
- Evidence stays operator-local. No credential material, no personal-life context pulled into repo-owned artifacts — fail closed and leave it out.
- New Skill Unlocked: starframe-quest-pr-review-verify-cycle
- starframe-quest-pr-review-verify-cycle Leveled up to 1
