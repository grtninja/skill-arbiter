---
name: starframe-quest-skill-admission-pipeline
description: Execute the skill admission pipeline quest: candidate, validate, promote, ledger with fail-closed gates.
---

# Skill Admission Pipeline Quest

## Workflow

Execute the master execution loop — receive task > plan > set goal > entry skill > chain > fail closed/complete > recheck > repeat — against the checkpoints in `plugins/quest-chains/skill-admission-pipeline/1.0.0/chain.json`.

1. Read `chain.json`. It is the immutable upstream evidence source: never edit the chain in place. A changed chain ships as a new versioned directory, never a mutation of `1.0.0`.
2. Walk the checkpoints in order. Each checkpoint names its master-loop stage and the skill slots to invoke. Invoke the slots by name; only the 13 recognized slots are chainable here.
3. Record evidence per checkpoint exactly as the `evidence` field demands (candidate intake, validator output, policy verdicts, admission bundle, ledger entry, handoff).
4. At the chain stage, move the candidate through the private-first SOP: validate (frontmatter, schema, source legitimacy, artifact hygiene), then policy-gate review, then promote only on passing verdicts, then record the promotion in the trust ledger as institutional memory.
5. Fail closed on any gate failure: the candidate is rejected and quarantined, never auto-promoted. External or third-party lessons remain candidates until validated against live repo evidence.
6. The recheck stage IS the critic: it verifies the run against the chain's completion criteria and records a critic verdict with evidence. A quest completes ONLY when the plugin's skill chain runs to the `complete` terminal state and the critic passes. Fail-closed is a valid loop terminal but NOT a completion — it routes to retry, not to XP. No XP accrues on fail-closed. All checkpoint statuses are one of: pending, done, failed, skipped.

## Fail-closed rules

- No candidate enters the admitted chainable pool without both validator and policy-gate passing verdicts on record.
- Pulse or external signals are candidate-generation inputs only; they never outrank validation results or ledger truth.
- Completion requires every completion_criteria item in `chain.json` to be verifiable from recorded evidence.

## Boundaries

- Private-first: internal repo work and private governance updates land first; promotion to any external lane needs the owning repo's own export path and explicit authorization.
- No credential material, no personal-life context pulled into repo-owned artifacts — fail closed and leave it out.
- Evidence stays operator-local.
- New Skill Unlocked: starframe-quest-skill-admission-pipeline
- starframe-quest-skill-admission-pipeline Leveled up to 1
