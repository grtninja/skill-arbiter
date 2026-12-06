---
name: local-model-first-routing
description: Validate an explicitly selected local or hosted route against Windows capability, residency, GPU lease, workstation mode, and current load without silently substituting another model.
metadata:
  author: grtninja
  canonical_source: https://github.com/grtninja/skill-arbiter
---
# Local Model First Routing

Use this skill to validate the operator-selected route for a private STARFRAME task. Verify the newest operator instruction first and preserve the requested model, output class, and workstation mode.

## Operator-selection-first contract

`model-route-selection` owns final route-record normalization. This skill supplies
the local capability/load verdict:

- `operator_selection` must name model, route, route family (`local` or `hosted`),
  selected tier/reasoning when applicable, and workstation mode.
- Support hosted remote, one large local model, or multiple local models discovered
  in the current catalog. Never encode 3x 9B residency, a fixed local worker count,
  or an automatic model load.
- `gaming-safe` and `low-vram` modes preserve foreground headroom and may block an
  incompatible selected local route. They do not choose a different model.
- A nonresident local selection, missing admitted tool capability, invalid lease,
  insufficient VRAM margin, or incompatible current load returns
  `selected_route_blocked` with the exact failed fields.
- Only a missing or malformed operator selection is a fail-closed selection error.
  Do not silently escalate, downgrade, or retry into another model.

## Deterministic decision record

Create one JSON record with: `task_class`, `operator_selection`, `workstation_mode`,
`tool_compatibility`, `windows_root_ready`, `model_resident`, `gpu_resource_lease`,
`vram_margin_sufficient`, `current_load_compatible`, `continuity_suitable`,
`selected_model`, `reasoning_effort`, `local_or_hosted_reason`,
`selected_route_state`, `budget_stop_condition`, `operator_intent_verified`, and
`result_acceptance_state`.

## Local admission decision

An explicitly selected local worker is executable only when all are true:

- the task can use the worker's admitted tools without missing privileged/exclusive hosted capability;
- inputs/outputs use Windows-visible approved roots;
- the selected local model is resident; this skill never starts or loads it;
- a GPU/resource lease exists and no concurrent VRM, AvatarCore, or media-heavy job would be started;
- local continuity/token window is suitable for the task; and
- the requested acceptance gate is not a Sol-only arbiter/P0 decision.

If any condition fails, record the failed condition and return the selected route as
blocked. A separately selected hosted route is checked against its own capability
and tier requirements. Luna, Terra, Sol, and explicit Spark constrain the selected
hosted dispatch; they are not automatic substitutions.

## Fallback and stop rule

No automatic fallback chain exists. If local proof fails, retain the evidence and
keep the selection for operator review; do not call local incapable without a
bounded failed probe. Stop execution on a missing Windows root, lease, compatible
tool bridge, residency, VRAM margin, or required hosted tier rather than silently
substituting a concurrent media/VRM/avatar job.

Evidence booleans are strict JSON booleans. Missing values and truthy stand-ins
such as `"true"`, `"false"`, `1`, `0`, or `null` are not proof and keep the
operator-selected route blocked.

## Acceptance

Verify actual result acceptance after routing. A local response, route decision, or model listing is support evidence only until the requested visible/operator output passes.

## Validation

```powershell
python scripts\decide_local_route.py references\decision-fixtures.json
python -m unittest discover -s tests -p 'test_*.py'
```

New Skill Unlocked: LocalModelFirstRouting
LocalModelFirstRouting Leveled up to 2
