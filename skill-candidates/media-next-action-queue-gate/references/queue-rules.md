# Media next-action queue rules

## Required ordering

1. Active project acceptance/review or bounded repair authorization
2. Active project route admission required to unblock that repair
3. Legacy backlog only if the active project is operator-accepted or explicitly deprioritized
4. New-project execution last

## Required fail-closed behaviors

- If `active_project_final_operator_accepted=false`, every new-project execution action is blocked.
- If a visible final candidate exists, operator review should be the first ready action unless the operator has already rejected it and a bounded repair authorization gate is now first.
- If a future project has only planning artifacts, keep it blocked for execution and mark the plan as planning-only.

## Alignment rule

Top-level queue state must be regenerated when subordinate queues materially change, especially:

- audio route admission,
- asset inventory,
- route smoke readiness,
- resource-guarded repair authorization,
- final-candidate acceptance/rejection.

## Exact blocker examples

- `bubble_bath_final_output_not_operator_accepted`
- `bubble_bath_repeatability_not_final_ready`
- `legacy_media_backlog_not_advanced_before_new_project_execution`
- `missing:audiocraft_repo`
- `missing:comfy_musicgen_models`
- `explicit_operator_authorization_pending`

Avoid generic blockers when an exact blocker is available.
