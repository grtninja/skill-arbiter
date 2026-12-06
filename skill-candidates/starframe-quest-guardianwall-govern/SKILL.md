---
name: starframe-quest-guardianwall-govern
description: Execute the GuardianWall governance quest: synthetic scan, deterministic findings, redacted evidence, explicit policy decisions, proposal-based remediation with rollback.
---

# GuardianWall Governance Quest

## Workflow

Execute the master execution loop — receive task > plan > set goal > entry skill > chain > fail closed/complete > recheck > repeat — against the checkpoints in `plugins/quest-chains/guardianwall-govern/1.0.0/chain.json`.

1. Read `chain.json`. It is the immutable upstream evidence source: never edit the chain in place. A changed chain ships as a new versioned directory, never a mutation of `1.0.0`.
2. Walk the checkpoints in order. Each checkpoint names its master-loop stage and the skill slots to invoke. Invoke the slots by name; only the 13 recognized slots are chainable here.
3. Record evidence per checkpoint exactly as the `evidence` field demands (path-separation validation, scan plan, synthetic scan output, redacted evidence, policy decisions, proposal, rollback plan).
4. At the chain stage: validate path separation before enumeration — a detected overlap preserves state and returns the corrected configuration; run the synthetic scan deterministically and side-effect-free; build redacted GuardianTrace evidence as append-only hash-chained records; make explicit policy decisions and put every remediation behind an operator-reviewed proposal with a rollback plan and explicit execution ownership. No silent remediation, ever.
5. Fail closed on any gate failure: preserve current state, report the overlap or mismatch with exact roots and reason, and route to retry. A fail-closed run is a valid loop terminal but not a completion, and no XP accrues.
6. The recheck stage is **the critic**: verify the run against every completion criterion in `chain.json` and record the critic verdict with evidence. A quest completes only when the skill chain reaches the `complete` terminal state with an acceptable critic pass. Fail-closed routes to retry with no XP.
7. All checkpoint statuses are one of: pending, done, failed, skipped.

## Fail-closed rules

- Path separation is validated before enumeration or artifact creation; overlap fails closed with state preserved.
- No live write runs without an operator-reviewed proposal, a rollback plan, and explicit execution ownership.
- Completion requires the `complete` terminal state, an acceptable critic pass against every check, and every completion_criteria item verifiable from recorded evidence.

## Boundaries

- Local-first: loopback services, local scan inputs and work artifacts; cloud services, external transfers, live writes, model or hardware control, and public publication activate only through Eddie's exact scoped authorization and their owning product contracts.
- Preserve private data, dirty work, existing target directories, deterministic behavior, and evidence lineage.
- Evidence stays operator-local. No credential material, no personal-life context pulled into repo-owned artifacts — fail closed and leave it out.
- New Skill Unlocked: starframe-quest-guardianwall-govern
- starframe-quest-guardianwall-govern Leveled up to 1
