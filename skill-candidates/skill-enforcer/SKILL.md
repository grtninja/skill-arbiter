---
name: "skill-enforcer"
metadata:
  author: "grtninja"
  canonical_source: "https://github.com/grtninja/skill-arbiter"
description: "Enforce cross-repo policy and boundary alignment before completion. Use when a request touches multiple repositories, shared contracts, or policy docs that must stay synchronized."
---

# Skill Enforcer

Use this skill to fail closed on cross-repo policy drift.

## Workflow

1. Enumerate touched repositories and classify each change lane.
2. Read governing policy docs for each touched repo (`AGENTS.md`, `BOUNDARIES.md`, and repo-specific runbooks when present).
3. Validate required gates and doc lockstep rules for each lane.
4. Identify conflicts across repo policies, contracts, required commands, active code/config, generated surfaces, and versioned assumptions.
5. When any active conflict, stale semantic, self-defeating rule, or oscillating fix is present, invoke `$paradox-conflict-resolver` before implementation continues. Eddie's newest explicit instruction is the active task's authoritative semantic state; where it is silent, current canonical source outranks derived or historical state.
6. Reject stale contradictory state as a blocker rather than preserving it as an implicit fallback.
7. Check whether the lane produced a reusable workflow lesson that belongs in a skill.
8. Report one consolidated pass/fail decision with explicit blockers and any skill-curation action or deferral.

## Required Checks

- Policy docs do not contradict each other for shared workflows.
- Active code, configuration, tests, skills, generated files, and compatibility paths do not preserve stale semantics that contradict Eddie's newest instruction or the current canonical contract.
- Shared API/schema contracts remain compatible across touched repos.
- Required validation commands are run (or explicitly blocked with target-host rerun steps).
- Placeholder and privacy rules are preserved in changed docs/skills.
- Confirmed workflow lessons are either encoded in the smallest relevant skill or logged as a concrete follow-up with the reason it was deferred.

## Commands

From this repo root (adjust paths as needed for other repos):

```bash
python3 scripts/check_private_data_policy.py
python3 scripts/check_release_hygiene.py
```

For cross-repo policy references:

```bash
rg -n "AGENTS.md|BOUNDARIES.md|SCOPE_TRACKER|HEARTBEAT.md|preflight" -S .
```

## Scope Boundary

Use this skill only for cross-repo policy enforcement and alignment checks.

Do not use this skill as a substitute for repository-specific implementation skills.

## References

- `references/policy-alignment-checklist.md`

## Loopback

If policy alignment is unresolved:

1. Capture the conflicting claims with file-level evidence and semantic freshness/authority.
2. Run `$paradox-conflict-resolver` to isolate the conflict core and reject stale state.
3. Route back through `$skill-hub` only when a new skill chain is required after the conflict is resolved or explicitly classified as unresolved.
4. Resume only when the chain has one coherent current semantic and an explicit repair path.
