---
name: starframe-quest-responsible-disclosure
description: Execute the responsible disclosure quest: internally validated finding to verified external report, exact preview, single-purpose approval, readback proof.
---

# Responsible Disclosure Quest

## Workflow

Execute the master execution loop — receive task > plan > set goal > entry skill > chain > fail closed/complete > recheck > repeat — against the checkpoints in `plugins/quest-chains/responsible-disclosure/1.0.0/chain.json`.

1. Read `chain.json`. It is the immutable upstream evidence source: never edit the chain in place. A changed chain ships as a new versioned directory, never a mutation of `1.0.0`.
2. Walk the checkpoints in order. Each checkpoint names its master-loop stage and the skill slots to invoke. Invoke the slots by name; only the 13 recognized slots are chainable here.
3. Record evidence per checkpoint exactly as the `evidence` field demands (finding intake, program-fit router verdict, exact preview, approval record, submission result, triage record).
4. At the chain stage: run the exact preview with its hash-linked, secret-excluded evidence manifest and redacted derivatives; record the single-purpose approval under OS-level lock; submit only when preview hashes, provider identity, program snapshot, duplicate result, approval, and evidence-root inventory all match. A case is `SUBMITTED_VERIFIED` only after the provider returns a stable tracking identifier plus provider-confirmed program, payload, evidence, and receipt-reference correlations, with the same provider path reading that exact record back.
5. Fail closed on any mismatch: refuse the submission, handle the uncertain submission explicitly, preserve the finding, and route to retry. A fail-closed run is a valid loop terminal but not a completion, and no XP accrues. A button click, browser navigation, provider acknowledgement, or local receipt is never proof of a submission.
6. The recheck stage is **the critic**: verify the run against every completion criterion in `chain.json` and record the critic verdict with evidence. A quest completes only when the skill chain reaches the `complete` terminal state with an acceptable critic pass. Fail-closed routes to retry with no XP.
7. All checkpoint statuses are one of: pending, done, failed, skipped.

## Fail-closed rules

- Duplicate checks run before preview and immediately before submission; a duplicate fails closed.
- Approval is single-purpose and bound to the exact preview hashes; it is never reused.
- Completion requires the `complete` terminal state, an acceptable critic pass against every check, and every completion_criteria item verifiable from recorded evidence.

## Boundaries

- White-hat only, always: own accounts, safe-harbor terms, coordinated disclosure; no offensive tooling, no out-of-scope testing.
- Evidence stays operator-local. No credential material, no personal-life context pulled into repo-owned artifacts — fail closed and leave it out.
- New Skill Unlocked: starframe-quest-responsible-disclosure
- starframe-quest-responsible-disclosure Leveled up to 1
