---
name: "github-pr-private-merge-preflight"
metadata:
  author: "grtninja"
  canonical_source: "https://github.com/grtninja/skill-arbiter"
description: "Preflight private GitHub pull requests with ordered queue discipline, exact-head mergeability, branch-protection awareness, complete PR-body contracts, current review evidence, overlap detection, and repository-specific validation gates."
---

# GitHub Private PR Merge Preflight

## Affirmative mission

Apply high effort and thorough review across the complete private pull-request queue. Keep older work visible, bind every conclusion to the exact current head, resolve every actionable blocker, preserve repository ownership, and advance eligible PRs in an explicit, evidence-backed order.

Use direct affirmative language that names the required state: current head, complete body, current review, passing required checks, resolved findings, mergeable branch state, verified overlap disposition, and authorized merge order.

## Queue workflow

1. Build the owner-wide private PR inventory.
2. Sort open PRs by creation time and repository dependency order.
3. Review the oldest active lane first and record its exact disposition.
4. Capture the target PR snapshot:
   - repository and PR number;
   - head SHA and base SHA;
   - branch names;
   - draft state;
   - merge state;
   - review decision and current reviews;
   - required checks and current results;
   - branch-protection requirements;
   - unresolved review threads;
   - top-level PR conversation comments;
   - overlapping files, issues, branches, and PRs.
5. Validate the PR body against the repository's complete contract.
6. Run the current-head review chain:
   - repository guidance and ownership review;
   - open-PR overlap review;
   - defensive white-hat review;
   - current-head Codex Code Review evidence;
   - local review-coder evidence when available;
   - complete changed-surface validation;
   - documentation, manifest, package, startup, and runtime contract checks.
7. Resolve every actionable finding on the same branch and request one current-head rereview when the head changes.
8. Recompute mergeability from the new exact head.
9. Mark older lanes with a typed current disposition and keep the queue visible.
10. Merge the oldest eligible authorized lane after every required gate passes.
11. Refresh dependent PRs and continue through the queue.

## Repository-specific gates

### Version-bearing changes

For `pyproject.toml`, package manifests, plugin manifests, runtime version files, installer versions, and release markers:

- run the canonical version-consistency checker;
- align release order, package metadata, documentation, and generated manifests;
- verify upgrade and rollback behavior.

### Manifest, package, and README contracts

- run the repository hygiene validator;
- verify required fields and marker text;
- confirm package contents, installation entry points, and published metadata;
- synchronize README, scope, tracker, and release documentation.

### Startup, registration, cache, and persisted state

- exercise startup retry and recovery behavior;
- verify cache preservation and schema migration;
- establish authoritative live registration first;
- use controlled inventory fallback with explicit provenance;
- prove visible application acceptance when the changed surface is operator-facing.

### Process and runtime ownership

- bind each changed process generation to exact identity and lifecycle ownership;
- verify cleanup, listener release, unrelated-process survival, and replacement readiness;
- preserve durable receipts.

## Codex Code Review contract

Each private PR carries current-head Codex Code Review evidence before merge readiness.

- Place one standalone `@codex review` trigger in the PR body when the repository contract uses PR-body review.
- Place one follow-up trigger for a new head when current review evidence needs refresh.
- Treat connector acknowledgement as request acceptance.
- Treat a Codex review object or Codex-authored current-head clean/finding comment as completed review evidence.
- Collect `latestReviews`, review threads, and top-level PR conversation comments.
- Repair connector or repository authorization drift through the current private GitHub integration path.
- Keep third-party contribution authorization separate from private-repository authorization.

## Commands

Owner-wide private PR inventory:

```bash
gh search prs --owner <private-github-owner> --state open \
  --json number,title,repository,createdAt,updatedAt,url,isDraft
```

Exact PR snapshot:

```bash
gh pr view <number> --repo owner/repo \
  --json number,title,url,createdAt,updatedAt,isDraft,headRefName,baseRefName,headRepositoryOwner,mergeStateStatus,reviewDecision,statusCheckRollup,latestReviews,comments
```

Review threads:

```bash
gh api graphql -f query='
query($owner:String!, $repo:String!, $number:Int!) {
  repository(owner:$owner, name:$repo) {
    pullRequest(number:$number) {
      reviewThreads(first:100) {
        nodes {
          isResolved
          comments(first:20) {
            nodes {
              author { login }
              body
              path
              outdated
            }
          }
        }
      }
    }
  }
}' -F owner=<owner> -F repo=<repo> -F number=<number>
```

Top-level conversation comments:

```bash
gh api repos/<owner>/<repo>/issues/<number>/comments --paginate
```

Repository queue and local state:

```bash
gh pr list --repo owner/repo --state open --json number,title,createdAt,headRefName,baseRefName,url,isDraft
git status --short --branch
```

## Complete PR body contract

Use the repository's current template and include every required section. The shared baseline contains:

- `## Summary`
- `## Scope / completion`
- `## Root-cause inventory`
- `## Validation`
- `## Risk / rollback`
- `## Security & privacy`
- `## Boundary compliance`
- `## Docs updated`
- `## Remaining external dependencies`
- current-head review request and exact SHA.

A stricter repository contract extends this baseline.

## Merge-admission state

Admit merge readiness when current evidence establishes:

- exact head and base identity;
- complete PR body;
- current required checks;
- current required reviews;
- resolved actionable findings;
- mergeable branch state;
- branch-protection satisfaction;
- overlap disposition;
- repository-specific gates;
- privacy and security review;
- authorized queue order;
- explicit merge authority.

## Evidence packet

Capture:

- owner-wide queue snapshot;
- repository queue snapshot;
- exact-head PR snapshot;
- overlap analysis;
- unresolved and resolved review-thread evidence;
- top-level review comments;
- PR-body validation;
- focused and complete validation results;
- repository-specific version, package, startup, cache, lifecycle, and visible-app evidence;
- current-head Codex review evidence;
- typed disposition for each older lane;
- merge or continuation receipt.

## Typed continuation states

Use a direct state with the exact next action:

- `checks_in_progress`
- `review_in_progress`
- `additional_reviewer_required`
- `base_refresh_required`
- `pr_body_reconciliation_required`
- `repository_gate_repair_required`
- `overlap_reconciliation_required`
- `target_host_acceptance_required`
- `merge_authorization_required`

Each state preserves queue position, exact head, evidence, owner, and continuation command.

## Affirmative completion state

The preflight is complete when the full private queue is ordered and visible, the target PR is evaluated at its exact head, every actionable finding is resolved, required checks and reviews pass, repository-specific gates and privacy boundaries are proven, merge authority is explicit, and the PR is merged or carries one precise evidence-backed continuation state.
