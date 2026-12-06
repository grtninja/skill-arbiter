---
name: workflow-visible-completion-gate
description: Grade long-horizon agent work by operator-visible completion, useful-work
  artifacts, and time-horizon truth instead of proxy steps or benchmark chatter. Use
  when Workflow-GYM, StateBench, SWE-Evo, METR time-horizon, local-agent useful-work,
  or OpenClaw-style task completion claims need a candidate-only acceptance gate.
---

# Workflow Visible Completion Gate

Use this candidate skill when STARFRAME needs to decide whether a long-horizon workflow actually finished in an operator-visible way. This skill exists because route health, intermediate screenshots, benchmark mentions, reasoning-only finals, and partial step completion can all look like progress without satisfying the real task.

## Core workflow

1. Preserve the raw operator request and the explicit visible completion target.
2. Record the workflow class:
   - desktop/gui workflow,
   - repo/code workflow,
   - local-agent/tooling workflow,
   - media workflow,
   - data/provenance workflow.
3. Record the time-horizon and completion truth:
   - `metr_time_horizon`,
   - expected step count or phase count,
   - whether completion is single-step, multi-step, or open-ended.
4. Record useful-work evidence:
   - concrete artifact path, patch, packet, render, validated file, or visible app state,
   - whether the final answer is reasoning-only, support-only, or materially complete.
5. Grade visible completion:
   - `workflow_gym_visible_completion`,
   - `state_bench_experience_improvement`,
   - `swe_evo_long_horizon_repo`,
   - operator-visible proof or exact blocker.
6. Fail the gate if the lane substitutes:
   - benchmark chatter,
   - step-count theater,
   - reasoning-only final,
   - support packet without deliverable,
   - intermediate route health in place of final completion.
7. Route failures:
   - `$operator-intent-consistency-gate` for anti-proxy repair,
   - `$subagent-local-admission` when the missing gap is local-agent usefulness,
   - `$guardiantrace-provenance` when the lane needs a durable high-impact record.

## Required fields

- `raw_operator_instruction`
- `workflow_class`
- `visible_completion_target`
- `time_horizon_class`
- `useful_work_artifact`
- `actual_output_class`
- `visible_proof_state`
- `workflow_gym_visible_completion`
- `state_bench_experience_improvement`
- `swe_evo_long_horizon_repo`
- `metr_time_horizon`
- `candidate_only`
- `completion_passed`
- `repair_route`

## Suggested vocabulary

### `workflow_class`

- `desktop_gui`
- `repo_code`
- `local_agent_tooling`
- `media_pipeline`
- `data_provenance`

### `time_horizon_class`

- `single_step`
- `multi_step_short`
- `multi_step_long`
- `open_ended_operator_loop`

### `actual_output_class`

- `primary_deliverable_present`
- `support_artifact_only`
- `reasoning_only_final`
- `partial_step_only`

### `visible_proof_state`

- `visible_proof_present`
- `support_only`
- `proof_missing`
- `operator_review_pending`

## Guardrails

- Do not let benchmark references self-authorize readiness.
- Do not let route health or one successful intermediate step stand in for whole-workflow completion.
- Do not count reasoning-only finals or empty finals as useful work.
- Do not claim long-horizon completion without the final visible artifact or an exact blocker.

## Validation

Run focused validation for this candidate only:

```bash
python3 $CODEX_HOME/skills/.system/skill-creator/scripts/quick_validate.py skill-candidates/workflow-visible-completion-gate
python3 $CODEX_HOME/skills/skill-auditor/scripts/skill_audit.py --skills-root skill-candidates --include-skill workflow-visible-completion-gate --json-out /tmp/workflow_visible_completion_skill_audit.json
python3 scripts/audit_skill_request_neutering.py skill-candidates/workflow-visible-completion-gate --skip-dir .system --json-out /tmp/workflow_visible_completion_request_neutering.json
python3 $CODEX_HOME/skills/skill-auditor/scripts/local_compute_tool_blocker_audit.py --skills-root skill-candidates --include-skill workflow-visible-completion-gate --require-guardiantrace-consensus --json-out /tmp/workflow_visible_completion_local_compute.json
python3 $CODEX_HOME/skills/skill-arbiter-lockdown-admission/scripts/artifact_hygiene_scan.py skill-candidates/workflow-visible-completion-gate --fail-on-found --json-out /tmp/workflow_visible_completion_artifact_hygiene.json
python3 skill-candidates/workflow-visible-completion-gate/scripts/build_workflow_completion_packet.py --fixture benchmark_claim_only --output /tmp/workflow_visible_completion_fixture.json
python3 skill-candidates/workflow-visible-completion-gate/scripts/validate_workflow_completion_packet.py /tmp/workflow_visible_completion_fixture.json --fail-on-incomplete
```

## Companion skills

- `$operator-intent-consistency-gate`
- `$subagent-local-admission`
- `$guardiantrace-provenance`
- `$skill-auditor`
- `$skill-arbiter-lockdown-admission`
- `$docs-alignment-lock`
