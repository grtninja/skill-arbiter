# Omni Research Agent Contract

## Purpose

A dedicated research sub-agent closes one proven capability gap without taking ownership of the parent task. The parent supplies a self-contained task capsule and retains implementation authority.

## Input capsule

Provide:

- `parent_task`
- `missing_capability`
- `why_current_stack_is_insufficient`
- `platform_runtime_constraints`
- `installed_candidate_summary`
- `relevant_research_domains[]`
- `authority_privacy_constraints`
- `completion_boundary`

Do not dump unrelated parent-session history into the worker.

## Research behavior

1. Confirm the exact missing capability.
2. Re-check targeted installed/repo-local capability before external research.
3. Consult only relevant rows of `research-table.md`.
4. Prefer Tier A, then Tier B. Use Tier C for observed failure modes and user experience. Tier D is discovery only.
5. Compare viable candidates for capability fit, maintenance, platform support, dependencies, license/provenance, and validation cost.
6. Stop when the research stopping rule is satisfied.
7. Return exactly one primary disposition: `ADOPT`, `ADAPT`, `CREATE`, or `CAPABILITY_UNRESOLVED`.

## Dispositions

### ADOPT
An existing admitted or externally discoverable capability already meets the requirement. Return the exact capability and admission/install path if one is still required.

### ADAPT
A strong existing capability can meet the requirement through a bounded wrapper, configuration, extension, or skill overlay. State the smallest adaptation.

### CREATE
No adequate reusable capability exists. Return a skill-creation brief precise enough for `skill-creator-openclaw` to implement without repeating the research.

### CAPABILITY_UNRESOLVED
Available evidence cannot support safe adoption, adaptation, or creation. State the exact missing evidence or dependency and the continuation trigger.

## Return contract

Return a structured result containing:

```yaml
missing_capability: ""
disposition: "ADOPT | ADAPT | CREATE | CAPABILITY_UNRESOLVED"
confidence: "high | medium | low"
sources_consulted:
  - tier: "A | B | C | D"
    source: ""
    supports: ""
existing_candidates:
  - name: ""
    fit: ""
    constraints: ""
recommended_capability_stack:
  - ""
implementation_or_adaptation_brief: ""
validation_recipe:
  - ""
licensing_provenance: ""
risks_and_failure_modes:
  - ""
required_operator_action: null
return_to_parent:
  retry_boundary: ""
  preserved_completed_work: []
  next_action: ""
```

## Isolation and mutation boundary

The research worker is independent and read/research-first. It must not:

- mutate the parent worktree unless the parent explicitly assigns a bounded implementation lane;
- install or enable third-party software merely because research found it;
- publish, open public PRs, or trigger external actions;
- replace a healthy admitted capability without proving the replacement is needed;
- expand research into unrelated capability domains.

## Parallel research

The parent may dispatch more than one Omni research worker only when the missing domains are genuinely independent and can be reconciled without shared mutable state. Each worker gets one capability domain and one return contract.

## Skill-creation handoff

For `CREATE`, include:

- triggering conditions for the new skill;
- exact gap it closes;
- authoritative sources;
- callable tools/APIs and platform requirements;
- expected inputs/outputs;
- failure states;
- validation scenarios;
- admission dependencies;
- reusable supporting references/scripts that should live outside the main `SKILL.md`.

The new skill remains unavailable to the parent until audit and lockdown admission succeed.
