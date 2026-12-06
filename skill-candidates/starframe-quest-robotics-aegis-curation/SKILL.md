---
name: starframe-quest-robotics-aegis-curation
description: Execute the Aegis curation quest: curate the Project Aegis corpus onto a branch and through a PR on the private robotics repo.
---

# Aegis Curation Quest

## Workflow

Execute the master execution loop — receive task > plan > set goal > entry skill > chain > fail closed/complete > recheck > repeat — against the checkpoints in `plugins/quest-chains/robotics-aegis-curation/1.0.0/chain.json`.

1. Read `chain.json`. It is the immutable upstream evidence source: never edit the chain in place. A changed chain ships as a new versioned directory, never a mutation of `1.0.0`.
2. Walk the checkpoints in order. Each checkpoint names its master-loop stage and the skill slots to invoke. Invoke the slots by name; only the 13 recognized slots are chainable here.
3. Record evidence per checkpoint exactly as the `evidence` field demands (corpus source, lane plan, goal record, manifest review, curation manifest, branch plus PR).
4. At the chain stage: curate the Aegis papers, prototypes, and design notes into a keep/exclude manifest with doctrine-alignment notes — mind-first, trust-stack-first — then open the work on a feature branch with a PR that credits Muse and uses the PR thread as the cross-machine coordination lane. Nothing pushes to main.
5. Fail closed on any gate failure: curation stays preserved on the branch, the PR stays open, no merge happens. A fail-closed run routes to retry — it is a valid loop terminal but not a completion, and no XP accrues.
6. The recheck stage is **the critic**: verify the run against every completion criterion in `chain.json` and record the critic verdict with evidence. A quest completes only when the skill chain reaches the `complete` terminal state with an acceptable critic pass. Fail-closed routes to retry with no XP.
7. All checkpoint statuses are one of: pending, done, failed, skipped.

## Fail-closed rules

- No direct push to main, ever; no merge without Eddie's direction after on-hardware verification.
- The repo stays private; public export needs the owning repo's export path and explicit authorization.
- Completion requires the `complete` terminal state, an acceptable critic pass against every check, and every completion_criteria item verifiable from recorded evidence.

## Boundaries

- Private-first: the robotics repo is private and stays private.
- Defense only, always; white-hat only, always. No offensive tooling.
- No AI mesh editing of the hand-built MetaHuman — hard boundary.
- Evidence stays operator-local. No credential material, no personal-life context pulled into repo-owned artifacts — fail closed and leave it out.
- New Skill Unlocked: starframe-quest-robotics-aegis-curation
- starframe-quest-robotics-aegis-curation Leveled up to 1
