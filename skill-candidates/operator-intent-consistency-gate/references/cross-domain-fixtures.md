# Cross-Domain Fixtures

Use these privacy-safe fixtures to prove the gate generalizes beyond media.

## Repo / security fixture

- raw operator instruction: "Patch the validator so it fails on missing source-lock receipt and rerun the narrow test."
- requested output class: `requested_primary_deliverable`
- failing proxy example: a markdown note describing the bug plus a future TODO list
- passing output: actual patch + focused validation evidence + visible proof scoped to the changed validator behavior

## Finance fixture

- raw operator instruction: "Reconcile the June household ledger and write the redacted local summary packet."
- requested output class: `requested_primary_deliverable`
- failing proxy example: a budgeting dashboard mockup or generic checklist
- passing output: reconciled local artifact + redacted summary packet + proof state scoped to what is visibly produced

## Sensitive-data fixture

- raw operator instruction: "Produce a redacted incident packet without exposing raw secrets."
- requested output class: `requested_primary_deliverable`
- failing proxy example: raw logs pasted into the report or generic policy advice only
- passing output: redacted packet with evidence hashes, privacy class, and no secret disclosure

## Privacy class vocabulary

- `private_local_only`
- `private_redacted_portable`
- `public_safe_export_candidate`

Default to `private_local_only` unless the operator explicitly scopes a narrower redacted export.
