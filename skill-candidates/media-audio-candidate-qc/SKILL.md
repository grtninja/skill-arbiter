---
name: media-audio-candidate-qc
description: Review local media audio or lipsync candidates against operator playback, voice-calibration, mouth-motion, forward-only speech, and final-project promotion gates. Use when a Media Workbench queue points to a single current Penny voice candidate, Bubble Bath-like audio candidate QC, PennyVoiceLab playback packs, MuseTalk/MultiTalk speech-reset planning, or any local voice-plus-visible-proof candidate that must be accepted, repaired, or quarantined before the next clip advance.
---

# Media Audio Candidate QC

Use this candidate skill when route admission is no longer the bottleneck and the next real question is: "is this one voice or lipsync candidate actually good enough to advance the project?" The output is a local QC/promotion verdict, not a runtime mutation.

Read `references/review-gate.md` for the compact status vocabulary and required evidence fields.

## Core rule

Keep exactly one current operator-review candidate when possible. Do not leave Eddie sorting through a confusing WAV pile or treat multiple rough takes as equivalent progress. A single candidate can be:

- accepted for the next local step,
- rejected with exact repair notes,
- support-positive but not promotable,
- blocked pending visible mouth-motion proof.

## Non-negotiable boundaries

1. Local-only and private-only. No cloud upload, public export, or repo commit of private audio/media.
2. This skill does not submit Comfy jobs, clear queues, restart workers, or mutate PennyVoiceLab runtime.
3. Audio acceptance alone is not final media acceptance.
4. Speech clips remain forward-only. No reversed dialogue, yoyo mouth movement, or proxy loop hacks.
5. A candidate cannot advance from "good WAV" to project-ready without the required visible proof for the next lane.

## Candidate classes

Classify the thing under review as one of:

- `single_audio_candidate`
- `voice_variant_pack`
- `audio_visual_pair_candidate`
- `lipsync_clip_candidate`
- `speech_reset_candidate`
- `support_only_voice_route_state`

## Review workflow

1. Read the current operator-review packet first:
   - single-candidate manifest,
   - voice calibration gate,
   - project next-action queue,
   - speech-reset workflow or lipsync packet when present.
2. Confirm there is one authoritative candidate path for Eddie playback. If not, fail the review with an exact folder/selection blocker.
3. Grade the audio itself:
   - identity / likeness to Penny,
   - age-band / tone fit,
   - prosody and affect,
   - line intelligibility,
   - noise / artifact / clipping issues.
4. Grade the visual coupling requirement when the next step needs it:
   - mouth movement exists,
   - expression matches the line,
   - source lock and framing remain intact,
   - no reverse/boomerang speech motion,
   - end keyframe can seed the next clip cleanly.
5. Decide the next promotion state:
   - keep for operator playback,
   - reject and repair,
   - accepted audio only,
   - accepted for lipsync smoke,
   - accepted for forward speech reset,
   - accepted for final mux candidate.
6. Record the next exact owner action and the blockers that still prevent final use.

## QC dimensions

Always check these explicitly:

- `voice_identity_match`
- `tone_age_fit`
- `prosody_affect_fit`
- `line_intelligibility`
- `operator_preference_signal`
- `mouth_motion_match` when visual proof is required
- `forward_only_speech_rule`
- `source_lock_preserved`
- `clean_next_keyframe_or_reset_anchor`
- `final_media_readiness_boundary`

## Required statuses

Use one status only:

- `operator_playback_pending`
- `operator_rejected_repair_required`
- `audio_pass_visual_pending`
- `accepted_for_lipsync_smoke`
- `accepted_for_forward_speech_reset`
- `accepted_for_final_mux_candidate`
- `blocked_missing_visible_mouth_proof`
- `blocked_missing_single_current_candidate`

## Promotion rules

- `operator_playback_pending`: exactly one current candidate exists, but Eddie has not accepted it yet.
- `audio_pass_visual_pending`: the WAV is the best current option, but visible mouth/expression proof is still missing.
- `accepted_for_lipsync_smoke`: use only when the voice candidate is accepted and the next bounded step is a no-production lipsync smoke or coupling pass.
- `accepted_for_forward_speech_reset`: use only when the voice candidate plus current visible proof are strong enough to drive the next forward-only reset clip.
- `accepted_for_final_mux_candidate`: only after audio + visual + project intent all pass. This is still not final project acceptance.

## Required receipt

Write or update a QC receipt with:

```json
{
  "skill": "media-audio-candidate-qc",
  "candidate_class": "single_audio_candidate|voice_variant_pack|audio_visual_pair_candidate|lipsync_clip_candidate|speech_reset_candidate|support_only_voice_route_state",
  "status": "operator_playback_pending|operator_rejected_repair_required|audio_pass_visual_pending|accepted_for_lipsync_smoke|accepted_for_forward_speech_reset|accepted_for_final_mux_candidate|blocked_missing_visible_mouth_proof|blocked_missing_single_current_candidate",
  "authoritative_candidate_path": "windows path",
  "operator_acceptance_required": true,
  "audio_passed_gates": [],
  "visual_passed_gates": [],
  "failed_gates": [],
  "repair_notes": [],
  "next_exact_action": "string",
  "downstream_use_allowed": false,
  "privacy_class": "private_local"
}
```

## Fail-closed examples

Fail closed when:

- multiple candidate WAVs are still competing and no single current candidate folder exists,
- the audio sounds closer but still misses Penny identity,
- the line is good but mouth motion is missing,
- a speech-reset route wants to advance without visible forward-only proof,
- a receipt says `ready` but the operator has not actually heard/seen the candidate.

## Validation

Run focused validation for this candidate only:

```bash
python3 "$CODEX_HOME/skills/.system/skill-creator/scripts/quick_validate.py" skill-candidates/media-audio-candidate-qc
python3 skill-candidates/skill-auditor/scripts/skill_audit.py --skills-root skill-candidates --include-skill media-audio-candidate-qc --json-out /tmp/media_audio_candidate_qc_skill_audit.json
python3 scripts/audit_skill_request_neutering.py skill-candidates/media-audio-candidate-qc --skip-dir .system --json-out /tmp/media_audio_candidate_qc_request_neutering.json
python3 skill-candidates/skill-auditor/scripts/local_compute_tool_blocker_audit.py --skills-root skill-candidates --include-skill media-audio-candidate-qc --require-guardiantrace-consensus --json-out /tmp/media_audio_candidate_qc_local_compute.json
python3 skill-candidates/skill-arbiter-lockdown-admission/scripts/artifact_hygiene_scan.py skill-candidates/media-audio-candidate-qc --fail-on-found --json-out /tmp/media_audio_candidate_qc_artifact_hygiene.json
```

## Companion skills

- `$media-audio-route-admission`
- `$media-next-action-queue-gate`
- `$media-resource-guarded-redo`
- `$media-output-anchor-qc`
- `$media-learning-feedback-loop`
- `$starframe-adult-mode-media-governance`
- `$penny-voice-lab-governance`
- `$operator-intent-consistency-gate`
