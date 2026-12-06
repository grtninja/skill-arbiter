# Private PR local status validation

GitHub currently expects `python-checks` and `local-secret-hygiene` on the
exact private pull-request head. The checked-in hosted workflows run after a
`main` push; `scripts/publish_local_pr_statuses.py` is the local PR producer.

Use a clean checkout of the exact PR head. Resolve the current 40-character
head and base commit IDs from GitHub, and keep the receipt outside the tested
worktree. Run a receipt-only pass first:

```text
python scripts/publish_local_pr_statuses.py --repository <PRIVATE_REPO_A> \
  --pr-number <PR_NUMBER> --sha <EXACT_HEAD_SHA> --base-ref <EXACT_BASE_SHA> \
  --repo-root . --receipt <PRIVATE_RECEIPT_PATH>
```

The producer checks the local Git tree, runs the repository's Python, release,
UI, privacy, secret, and public-readiness plans, then writes command results.
It keeps test cache and temporary runtime state beside the private receipt.
`--post` repeats validation and requires the open remote PR to still point to
the same head and base before writing either GitHub commit status. It posts a
failure for a failed context, never a success for that context. The receipt
records status API and readback failures separately from local test results.
Publication requires both required contexts exactly once. `--context` can
select a subset for receipt-only diagnosis but cannot publish a partial gate.

```text
python scripts/publish_local_pr_statuses.py --repository <PRIVATE_REPO_A> \
  --pr-number <PR_NUMBER> --sha <EXACT_HEAD_SHA> --base-ref <EXACT_BASE_SHA> \
  --repo-root . --receipt <PRIVATE_RECEIPT_PATH> --post
```

Use only the authenticated private-repository GitHub connection. If the status
write is rejected by authorization or automatic review, preserve the receipt
and hand the exact API operation to the repository owner. Publishing statuses
does not merge a PR or change branch protection. Recheck the live PR head,
contexts, and required review before the sole merge owner acts.
