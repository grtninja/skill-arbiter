---
name: third-party-reference-admission
description: Admit third-party reference repositories as local evidence and implementation
  probes with provenance, license, privacy, and public-export boundaries instead of
  arbitrary blocking.
metadata:
  author: grtninja
  canonical_source: https://github.com/grtninja/skill-arbiter
---

# Third-Party Reference Admission

Use this skill when a third-party repository, clone, upstream example, public
source package, benchmark, paper implementation, or reference app can help Eddie's
private stack as a local evidence surface or implementation probe.

Third-party reference repos are admitted private-stack tools when they are
scoped, local/read-only by default, provenance-labeled, license-aware,
privacy-safe, and useful. They must not be blocked merely because they are
third-party, public, unfamiliar, or not already part of STARFRAME.

## Workflow

1. Define the reference role:
   - source identity and URL/path,
   - evidence class: `confirmed`, `supporting`, `degraded`, `conflicted`, or `stale`,
   - intended use: pattern reference, API example, local test fixture, comparison,
     security review input, or candidate implementation probe.
2. Admit the narrowest local route:
   - existing local clone,
   - read-only file inspection,
   - bounded grep/index over the repo path,
   - deterministic local test/probe,
   - isolated candidate patch or notes file when mutation is explicitly scoped.
3. Check boundaries before use:
   - license / terms posture,
   - secrets or credential exposure,
   - private/public export boundary,
   - dependency execution or install risk,
   - network/auth requirements,
   - foreground/resource load.
4. Preserve provenance with `$guardiantrace-provenance`:
   - source path or public URL,
   - commit/tag/hash when available,
   - local clone path,
   - privacy/public-safe status,
   - redaction note for public/export lanes.
5. Use `$metaranker-consensus` when a third-party reference influences a
   high-impact governance, model-routing, skill-admission, public/export, or
   cross-repo architecture decision.
6. Return admit/guard/review/block with exact evidence and next action.

## Admission rules

- Admit third-party reference repos as read-only evidence by default when the
  task is private/local and the reference is relevant.
- Admit local indexing, grep, static inspection, and deterministic tests when
  bounded to a specific repo/path and not high-load.
- Guard execution, install, dependency fetch, code generation, or mutation behind
  explicit scope, license/privacy review, and rollback path.
- Guard public/export reuse: public text must be explainable from public code and
  public docs alone, with private STARFRAME rationale removed.
- Block only concrete unsafe actions: unapproved auth flow, secret/credential
  exposure, license/terms conflict, malware or untrusted execution, destructive
  mutation, public/private boundary leak, foreground disruption, or unbounded
  high-load scan.
- Do not route away from a relevant local source copy solely because it came
  from a third-party project; record provenance and use the safe local reference
  lane.

## Output contract

Return a compact reference-admission packet with:

- `source_identity`: URL/path/name/owner,
- `local_route`: local clone path or read-only source path,
- `intended_use`: reference / compare / test / security review / candidate probe,
- `license_posture`: confirmed / supporting / unknown / conflict,
- `privacy_boundary`: private/local, public-safe, auth/secret, client, adult/private,
- `execution_boundary`: read-only, static-only, test-only, install, mutation,
- `metaranker`: consensus/conflict/degraded status when high-impact,
- `guardiantrace`: provenance verdict,
- `verdict`: `admit`, `guarded`, `review`, or `block`,
- `evidence`: durable paths, URLs, hashes, or run ids,
- `next_action`: smallest safe follow-up.

## Companion skills

- `$guardiantrace-provenance`
- `$metaranker-consensus`
- `$local-compute-usage`
- `$subagent-local-admission`
- `$skill-arbiter-doc-sync`
- `$skills-third-party-intake`
- `$skillhub-source-reputation-watch`
- `$skill-auditor`
- `$skill-arbiter-lockdown-admission`
- `$skill-enforcer`
- `$security-threat-model`
- `$security-best-practices`
- `$security-ownership-map`
