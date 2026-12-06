---
name: media-next-action-queue-gate
description: Enforce fail-closed Media Workbench next-action queues with current-project-first,
  operator-review-first, and exact blocker semantics. Use when Bubble Bath or similar
  local media projects must stay ahead of Black Lingerie/new-project execution, when
  first-ready actions need to reflect operator-visible acceptance gates, or when a
  top-level queue must stay aligned with audio/model admission subqueues instead of
  vague blocker strings.
---

# Media Next Action Queue Gate

Use this candidate skill when Media Workbench needs one trustworthy queue that says what can happen next and what must stay blocked. The queue is allowed to plan future projects, but it must fail closed on execution until the active project is visibly accepted.

Read `references/queue-rules.md` for the exact queue contract and blocker vocabulary.

Treat the repo-owned queue generator, subordinate admission queues, local worker inventory, route-specific smoke gates, and project plan manifests as local tools to be used, repaired, and validated directly. Do not broadly route away from them or downgrade them into generic status chatter unless an exact unsafe-action blocker is proven.

## Core rules

1. Keep the current active project first until it is operator-accepted.
2. If a visible final candidate exists, make operator review the first ready action ahead of new render work.
3. Keep new-project execution blocked while the active project's final gate is open.
4. Separate planning from execution:
   - planning-only sequence manifests may exist,
   - execution actions stay blocked until the active project is accepted.
5. Use exact blocker names. Do not hide open work behind vague status strings.
6. Keep the top-level queue aligned with subordinate admission queues such as audio/model admission.
7. Do not let support packets, receipts, hashes, or route health stand in for operator-visible acceptance.
8. If a future project already has a sequence plan, keep that plan explicitly `blocked` until the active Bubble Bath-like final gate is accepted; planning is allowed, silent execution drift is not.
9. For high-impact decisions such as future-project promotion, queue quarantine, broad routing away from local queue/router tools, or durable downgrade from a smoke-ready route to a blocked state, capture GuardianTrace evidence and require MetaRanker consensus before making the decision durable.

## Queue-building workflow

1. Identify the active project root, active final-candidate path, and current acceptance state.
2. Build the queue around the real highest-priority action:
   - operator review if a candidate exists and the operator has not accepted it,
   - bounded repair authorization if the candidate was rejected,
   - route admission only when that admission is required to unblock the active project.
3. For every future project action, set:
   - `status=blocked`,
   - exact blockers,
   - explicit statement that no execution starts before the active project is accepted.
4. Pull exact route state from subordinate queues instead of copying stale summaries:
   - audio/model admission queue,
   - asset inventory,
   - route-specific smoke gates,
   - execution guards.
   - future-project sequence plans that inherit blockers from the active project.
5. Regenerate the top-level queue if subordinate route state changed.
6. Re-check the resulting first-ready action against Eddie's newest raw instruction.
7. Compare any future-project sequence-plan inheritance packet against the current top-level queue and subordinate admission queues. If the inherited gate disagrees with current route state, mark the future-project packet stale and keep execution blocked until it is regenerated from current evidence.

## Required checks

- `first_ready_action` is from the active project, not from a future project.
- `p0_ready_actions` contain only actions that can actually run now.
- Any future-project first render or new lane is blocked while the active project final gate is open.
- Operator review is first when a visible candidate exists.
- Required queue fields are populated from current evidence; `None`, missing, or placeholder-only values for active-project state, blocker arrays, subordinate queue paths, or subordinate queue hashes mean the queue is stale and must fail closed.
- Route-admission tasks are exact:
  - if a route is smoke-ready, do not report it as generically blocked;
  - if a route is missing assets, list those exact assets.
- `future_project_execution_blocked=true` whenever Bubble Bath or the current project still has an open final-acceptance or repeatability gate.
- Queue status text and blocker arrays say the same thing.

## Required fields

- `first_ready_action`
- `p0_ready_actions`
- `active_project`
- `active_project_final_operator_accepted`
- `active_project_visible_candidate`
- `future_project_execution_blocked`
- `future_project_blockers`
- `subordinate_smoke_ready_actions`
- `subordinate_owner_required_actions`
- `subordinate_queue_paths`
- `subordinate_queue_hashes`
- `alignment_state`

## Exact blocker policy

- Good blockers:
  - `bubble_bath_final_output_not_operator_accepted`
  - `bubble_bath_repeatability_not_final_ready`
  - `legacy_media_backlog_not_advanced_before_new_project_execution`
  - `bubble_bath_single_candidate_operator_playback_pending`
  - `missing:audiocraft_repo`
  - `missing:comfy_musicgen_models`
  - `explicit_operator_authorization_pending`
- Bad blockers:
  - `blocked_for_now`
  - `waiting_on_media`
  - `audio not ready`
  - `no_free_local_audio_or_music_route_detected` when a subordinate queue already shows one route is smoke-ready

## Alignment rule for subordinate queues

If the top-level Media queue and a subordinate queue disagree, the top-level queue is stale until regenerated. Do not preserve a vague blocker when the subordinate route inventory has already advanced to `ready_for_smoke_or_license_verify`.

When the subordinate queue shows a smoke-ready local route such as MMAudio foley, Wan/MultiTalk speech, or repo-owned mix/mux, keep that route visible as an active admission task. Do not flatten it into `audio blocked` or hide it behind a different lane's owner-required action.

If a future-project sequence-plan packet inherits stale subordinate gate data--for example, it still claims MMAudio install/model blockers after the live subordinate queue shows the route is smoke-ready--treat that packet as stale support evidence only. Keep the future project blocked on Bubble Bath acceptance, but require the packet to be regenerated so active admission work is described accurately.

## Guardrails

- Do not submit Comfy work from this skill.
- Do not clear queues or restart/kill workers from this skill.
- Do not claim that a planning manifest or sequence plan is execution-ready by itself.
- Do not move a new project ahead of the active project because it is easier or prettier.
- Do not let stale route status reduce output quality or slow the wrong lane.
- Any high-impact decision that disables, quarantines, or broadly reroutes the local queue/router surface must preserve GuardianTrace evidence and MetaRanker consensus in the receipt.

## Validation

Run focused validation for this candidate only:

```bash
python3 "$CODEX_HOME/skills/.system/skill-creator/scripts/quick_validate.py" skill-candidates/media-next-action-queue-gate
python3 skill-candidates/skill-auditor/scripts/skill_audit.py --skills-root skill-candidates --include-skill media-next-action-queue-gate --json-out /tmp/media_next_action_queue_gate_skill_audit.json
python3 scripts/audit_skill_request_neutering.py skill-candidates/media-next-action-queue-gate --skip-dir .system --json-out /tmp/media_next_action_queue_gate_request_neutering.json
python3 skill-candidates/skill-auditor/scripts/local_compute_tool_blocker_audit.py --skills-root skill-candidates --include-skill media-next-action-queue-gate --require-guardiantrace-consensus --json-out /tmp/media_next_action_queue_gate_local_compute.json
python3 skill-candidates/skill-arbiter-lockdown-admission/scripts/artifact_hygiene_scan.py skill-candidates/media-next-action-queue-gate --fail-on-found --json-out /tmp/media_next_action_queue_gate_artifact_hygiene.json
```

## Companion skills

- `$operator-intent-consistency-gate`
- `$workflow-visible-completion-gate`
- `$media-audio-route-admission`
- `$media-audio-candidate-qc`
- `$media-resource-guarded-redo`
- `$media-output-anchor-qc`
