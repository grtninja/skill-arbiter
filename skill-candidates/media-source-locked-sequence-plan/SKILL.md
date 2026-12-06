---
name: media-source-locked-sequence-plan
description: Build or review planning-only source-locked media sequence manifests from a
  staged image, accepted endpoint chain rules, and active-project blocker inheritance.
  Use when a Bubble Bath-adjacent future project like Black Lingerie needs beat-by-beat
  I2V planning, explicit accepted-endpoint chaining, same-subject/source-lock QC, and
  execution must stay blocked until the current project is operator-accepted.
---

# Media Source Locked Sequence Plan

Use this candidate skill when a local media lane needs a real sequence plan before render work begins. The output is a planning-only manifest or validation receipt, not a render submit.

Read `references/plan-contract.md` before writing or auditing a sequence plan.

## Core rules

1. A sequence plan may exist before execution, but it must say so plainly: planning is allowed, silent execution drift is not.
2. Every beat after the first must start from the accepted true endpoint of the previous beat, not from filenames, wishful continuity, or the original source restart.
3. Keep one active source lock:
   - staged source image for beat zero,
   - accepted endpoint keyframe for later beats,
   - explicit reset beat only when the story calls for it.
4. Preserve same-subject, same-scene, same-likeness expectations across the whole sequence plan.
5. Future-project sequence plans inherit blockers from the current active project when Eddie says that project stays P0.

## Sequence-planning workflow

1. Read the staged source manifest or source image receipt.
2. Read the current active-project gate:
   - top-level next-action queue,
   - active-project final gate,
   - repeatability packet if the future project inherits lessons from it.
3. Write the beat map:
   - beat id,
   - role (`i2v_setup`, `i2v_continuation`, `hold_or_reset_branch`, `speech_branch`, `repair_branch`),
   - motion intent,
   - source dependency,
   - target duration,
   - acceptance criteria,
   - handoff rule to the next beat.
4. Add inherited blockers when the plan is not yet executable:
   - current project final not accepted,
   - repeatability still open,
   - operator review still pending,
   - missing downstream route admission.
5. Record whether the plan is:
   - `planning_only_blocked`,
   - `planning_ready_waiting_active_project_acceptance`,
   - `planning_ready_for_first_render_after_gate_clear`.

## Required checks

- Beat 0 starts from the staged source image, not an untracked derivative.
- Later beats depend on accepted endpoints, not generic “continue from previous clip” prose alone.
- Every beat has explicit acceptance criteria for identity, motion readability, and continuity.
- The plan does not claim render readiness if the active project gate is still open.
- The plan names the exact blockers inherited from the active project instead of vague waiting text.

## Required fields

- `project_label`
- `project_root_windows`
- `source_lock`
- `ordered_sequence_steps`
- `first_render_candidate`
- `future_chain_recipe_stub`
- `operator_review_gates`
- `blockers`
- `current_project_inherited_gate`
- `planning_status`

## Guardrails

- Do not submit Comfy jobs from this skill.
- Do not treat a good plan as accepted footage.
- Do not hide missing continuity with yoyo, pingpong, crossfade, or “figure it out later” placeholders.
- Do not drop inherited Bubble Bath/current-project blockers just because the future project looks easier.

## Validation

Run focused validation for this candidate only:

```bash
python3 "$CODEX_HOME/skills/.system/skill-creator/scripts/quick_validate.py" skill-candidates/media-source-locked-sequence-plan
python3 skill-candidates/skill-auditor/scripts/skill_audit.py --skills-root skill-candidates --include-skill media-source-locked-sequence-plan --json-out /tmp/media_source_locked_sequence_plan_skill_audit.json
python3 scripts/audit_skill_request_neutering.py skill-candidates/media-source-locked-sequence-plan --skip-dir .system --json-out /tmp/media_source_locked_sequence_plan_request_neutering.json
python3 skill-candidates/skill-auditor/scripts/local_compute_tool_blocker_audit.py --skills-root skill-candidates --include-skill media-source-locked-sequence-plan --require-guardiantrace-consensus --json-out /tmp/media_source_locked_sequence_plan_local_compute.json
python3 skill-candidates/skill-arbiter-lockdown-admission/scripts/artifact_hygiene_scan.py skill-candidates/media-source-locked-sequence-plan --fail-on-found --json-out /tmp/media_source_locked_sequence_plan_artifact_hygiene.json
```

## Companion skills

- `$media-next-action-queue-gate`
- `$media-output-anchor-qc`
- `$media-resource-guarded-redo`
- `$starframe-adult-mode-media-governance`
- `$operator-intent-consistency-gate`
