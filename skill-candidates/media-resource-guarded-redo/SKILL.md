---
name: media-resource-guarded-redo
description: Prepare bounded one-attempt media redo or full-segment regeneration routes
  from accepted keyframes with resource guards, queue proof, and explicit playback-QC
  handoff. Use when a tail/spoken segment, continuation clip, or long-horizon media
  section is visibly wrong and must be repaired without queue stacking, worker churn,
  micro-patch theater, or runaway retries.
---

# Media Resource Guarded Redo

Use this candidate skill when the right next move is a bounded redo, not another vague retry. The focus is quality under pressure: preserve the exact accepted frame lineage, keep the system stable, and spend one deliberate attempt where it matters.

Read `references/redo-checklist.md` for the fixed guard checklist and allowed output states.

Treat the local worker, queue, resource-guard packet, keyframe extractor, and playback-QC surface as tools to use and validate directly. Do not route away from the local repair path unless an exact safety blocker is proven.

## Core rules

1. Start from the true accepted endpoint keyframe or accepted midframe.
2. Prefer coherent full-segment regeneration over stacking tiny midpoint repairs when motion still looks visibly stepped.
3. Submit at most one bounded redo attempt per authorized pass.
4. Require fresh queue/resource proof immediately before any submit.
5. Playback QC the landed output before authorizing the next segment.

## Redo workflow

1. Record the rejected candidate path and exact rejection reasons.
2. Identify whether the defect is:
   - visible stoppage,
   - bad turnback/touch/turnfront continuity,
   - spoken section not flowing,
   - voice mismatch,
   - repeated starter frame,
   - micro-patch still visible.
3. Choose the correct repair mode:
   - `full_segment_redo`,
   - `forward_only_speech_redo`,
   - `reset_clip_from_speech_end`,
   - `midpoint_generation_only` only when the motion gap is genuinely narrow.
4. Require resource guards:
   - running queue count = 0,
   - pending queue count = 0,
   - exact target worker identified,
   - single prompt only,
   - fresh VRAM/commit/resource proof,
   - no other broad queue stacking.
5. Produce the authorization packet, not the submit itself, unless the owning lane explicitly authorizes execution.
6. After landing, require playback QC before any next segment or final claim.

## Required fields

- `rejected_candidate_path`
- `rejection_reasons`
- `accepted_keyframe_source`
- `repair_mode`
- `resource_guard_packet`
- `queue_running_count`
- `queue_pending_count`
- `authorized_candidate_id`
- `submit_authorized`
- `expected_output_prefix`
- `playback_qc_required`

## When to escalate from small repair to full segment

Escalate to full-segment redo when:

- the last segment still visibly steps,
- the spoken region does not flow naturally,
- multiple midpoint fixes would be needed,
- continuity is broken across a longer action,
- the operator explicitly rejected the patchy look.

## Guardrails

- Do not stack multiple redo submissions.
- Do not use 8000 as a default submit target.
- Do not clear queues or kill workers from this skill.
- Do not replace missing motion with crossfades, yoyo, or boomerang proxies.
- Do not claim readiness from packets alone; landed output plus playback QC are required.

## Validation

Run focused validation for this candidate only:

```bash
python3 "$CODEX_HOME/skills/.system/skill-creator/scripts/quick_validate.py" skill-candidates/media-resource-guarded-redo
python3 skill-candidates/skill-auditor/scripts/skill_audit.py --skills-root skill-candidates --include-skill media-resource-guarded-redo --json-out /tmp/media_resource_guarded_redo_skill_audit.json
python3 scripts/audit_skill_request_neutering.py skill-candidates/media-resource-guarded-redo --skip-dir .system --json-out /tmp/media_resource_guarded_redo_request_neutering.json
python3 skill-candidates/skill-auditor/scripts/local_compute_tool_blocker_audit.py --skills-root skill-candidates --include-skill media-resource-guarded-redo --require-guardiantrace-consensus --json-out /tmp/media_resource_guarded_redo_local_compute.json
python3 skill-candidates/skill-arbiter-lockdown-admission/scripts/artifact_hygiene_scan.py skill-candidates/media-resource-guarded-redo --fail-on-found --json-out /tmp/media_resource_guarded_redo_artifact_hygiene.json
```

## Companion skills

- `$media-next-action-queue-gate`
- `$media-output-anchor-qc`
- `$operator-intent-consistency-gate`
- `$workflow-visible-completion-gate`
- `$local-compute-usage`
