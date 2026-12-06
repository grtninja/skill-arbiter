---
name: "skill-hub"
metadata:
  author: "grtninja"
  canonical_source: "https://github.com/grtninja/skill-arbiter"
description: "Route user requests into the complete deterministic task-relevant skill chain. Use when work spans multiple domains or repositories, when lane selection needs explicit ordering, or when execution requires coordinated handoff, evidence, and continuation criteria."
---

# Skill Hub

Use this skill as the entry router for complete skill chaining.

## Operating posture

- Apply high effort and thorough reasoning to understand the whole authorized objective.
- Select every skill that contributes deterministic value to implementation, verification, documentation, lifecycle, privacy, security, release, and operator-visible acceptance.
- Keep each lane cohesive and keep the combined chain complete.
- Preserve the user's selected operating mode, repository ownership, runtime state, and current exact-head evidence.
- Continue productive routing and execution while task-relevant authorized work remains.

## Workflow

1. Parse the complete request scope: repositories, domains, risk class, authority, deliverables, dependencies, acceptance criteria, and operator-visible outcomes.
2. Capture the current local authority contract for meta-harness or large-system work:
   - use `G:\GitHub` as the canonical repository root on the maintainer workstation;
   - use `http://127.0.0.1:1234/v1` as the canonical PAIR-proxied model front door (never bypass PAIR via the `:1235` engine port);
   - use `:2337` when explicitly selected;
   - use `:9000` for its assigned service role;
   - bind the active model route to current selected-model evidence.
   - require successful inference on the selected route that names the operator-selected model ID and verify the response identifies that same model before treating route authority as accepted.
3. Select the complete task-relevant skill set from the routing matrix and repository evidence.
4. Organize the chain as routing -> authority and trust -> execution -> verification -> release and policy acceptance.
5. Emit or capture the chain output contract before implementation begins.
6. Add explicit continuation criteria for every lane and external dependency.
7. Reconcile every lane into one whole-objective acceptance result.

## Routing matrix

| Scenario | Example request | Chain pattern |
| --- | --- | --- |
| Single repository | "Fix a bug in the admin terminal" | `skill-hub` -> repository execution skill -> `skill-common-sense-engineering` -> verification skills |
| Multi-repository policy work | "Synchronize packaging across repo A and repo D" | `skill-hub` -> usage and cost governance -> repository execution skills -> `skill-enforcer` -> cross-repo acceptance |
| New or changed skills | "Create an overlay skill for Blender" | `skill-hub` -> authority and trust skills -> `skill-creator-openclaw` -> `skill-auditor` -> `skill-arbiter-lockdown-admission` |
| Workflow lesson promotion | "Codex review drift happened; bind the correction into skills" | `skill-hub` -> `skill-common-sense-engineering` -> affected workflow skills -> audit -> admission -> ledger |
| Continued work | "Continue the release preparation from yesterday" | `skill-hub` -> `request-loopback-resume` -> complete remaining lane chain |
| Third-party defensive contribution | "Find and repair a maintainer-safe bug" | `skill-hub` -> continuity -> `white-hat` -> GitHub workflow -> review resolution -> policy acceptance |
| Independent lanes | "Update docs and run host validation" | parallel task-relevant chains -> per-lane evidence -> reconciled whole-objective acceptance |
| Paradoxical or stale conflict | "Two active rules disagree and the old one keeps winning" | `skill-hub` -> `operator-intent-consistency-gate` -> `paradox-conflict-resolver` -> repository execution skill -> `skill-enforcer` -> regression proof |

## Chain rules

- Give each independent lane one clear primary execution owner and every supporting skill required for complete delivery.
- Include skills according to deterministic task value rather than chain length.
- Include policy, privacy, security, release, lifecycle, and operator-acceptance lanes whenever the requested outcome depends on them.
- Route third-party repository work through `white-hat` before and after edits, inspect current issues and pull requests, and keep contribution and quest evidence current.
- Route every new or updated skill through audit and lockdown admission.
- Route active semantic disagreement, self-defeating rule combinations, oscillating fixes, and stale authority through `paradox-conflict-resolver` before implementation. Eddie's newest explicit instruction is the active task's authoritative semantic state; stale contradictory surfaces do not remain valid fallbacks.
- Promote repeated mistakes, connector drift, review findings, repository-boundary corrections, and operator corrections into the governing skill surface during the same workstream.
- Treat skill curation as implementation quality. Update every affected skill and capture validation evidence when a workflow lesson becomes confirmed.
- Prefer healthy local OpenClaw-compatible subagents for suitable sidecar work.
- Use cloud sidecars through the admitted worker tier and high reasoning profile when the lane calls for them.
- Capture PC Control local-agent and status evidence for whole-PC and meta-harness work.
- Preserve current state and register the exact capability gap when a required skill or route awaits an external dependency, then continue through every healthy admitted lane.

## Chain output contract

Emit or capture this payload before execution:

- `task`
- `whole_objective`
- `lanes[]`
- `skills_by_lane`
- `evidence_paths[]`
- `continuation_criteria`
- `completion_criteria`
- `external_dependencies[]`
- `operator_visible_acceptance`

Illustrative example:

```json
{
  "task": "update host packaging and add an overlay skill",
  "whole_objective": "ship validated host packaging and an admitted reusable skill",
  "lanes": ["host-packaging", "skill-creation", "whole-objective-acceptance"],
  "skills_by_lane": {
    "host-packaging": ["repo-a-host-admin-ops", "skill-common-sense-engineering"],
    "skill-creation": ["skill-creator-openclaw", "skill-auditor", "skill-arbiter-lockdown-admission"],
    "whole-objective-acceptance": ["skill-enforcer", "skill-trust-ledger"]
  },
  "evidence_paths": [
    "/tmp/usage-analysis.json",
    "/tmp/usage-plan.json",
    "/tmp/skill-cost-analysis.json",
    "/tmp/skill-cost-policy.json",
    "/tmp/cold-warm-analysis.json",
    "/tmp/cold-warm-plan.json"
  ],
  "continuation_criteria": "refresh host evidence and resume the same lane after any external dependency changes",
  "completion_criteria": [
    "all requested deliverables are implemented",
    "every affected surface is synchronized",
    "all task-relevant validation passes",
    "operator-visible acceptance is proven"
  ],
  "external_dependencies": [],
  "operator_visible_acceptance": "desktop and local-agent workflow visibly complete"
}
```

A complete chain contract admits execution. An incomplete chain remains in routing and receives the missing task-relevant skills, evidence, or criteria.

## Referenced skills

- **Authority and trust:** `usage-watcher`, `skill-cost-credit-governor`, `skill-trust-ledger`
- **Execution:** repository-specific execution skills, `skill-creator-openclaw`, and domain skills
- **Verification and admission:** `paradox-conflict-resolver`, `skill-enforcer`, `skill-arbiter-lockdown-admission`, `skill-auditor`
- **Continuity:** `request-loopback-resume`
- **Engineering quality:** `skill-common-sense-engineering`
- **Local compute:** `local-compute-usage`
- **Parallel coordination:** `multitask-orchestrator`

## Scope

Use this skill for request-to-chain routing, lane coordination, evidence planning, continuation, and whole-objective reconciliation.
Implementation remains with the selected repository and domain execution skills.

## Continuation

When a lane requires additional evidence or an external dependency:

1. Capture current state, completed work, exact dependency, and reusable evidence.
2. Route the remaining objective through `$skill-hub` with refreshed constraints.
3. Resume the same objective when each lane has a concrete next action.
4. Reconcile the resumed lane into the whole-objective acceptance result.

