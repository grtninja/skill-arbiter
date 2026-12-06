# Media audio candidate review gate

Use this reference when the next Media queue action is operator playback or audio candidate QC instead of model installation.

## Minimum evidence set

- current top-level media next-action queue
- single candidate manifest or exact current candidate folder
- voice calibration gate
- speech reset or lipsync workflow packet when the candidate is meant to drive visible speech
- operator note or current verdict when present

## Bubble Bath pattern

For Bubble Bath-style voice review, preserve these truths separately:

- `single current candidate`: exactly one WAV or one audio-visual candidate folder for Eddie playback
- `voice calibration`: pitch/tone/prosody candidate is the best current synthetic or real-pattern option
- `audio pass is not final pass`: visible mouth/expression proof still required when the next step is speech reset or speaking clip generation
- `forward-only speech`: no reverse or yoyo dialogue motion
- `promotion by lane`: operator playback -> lipsync smoke -> forward speech reset -> final mux candidate

## Exact blocker vocabulary

Prefer blockers like:

- `multiple_voice_candidates_not_collapsed_to_single_current_candidate`
- `operator_playback_pending`
- `penny_identity_still_not_close_enough`
- `mouth_motion_proof_missing`
- `speech_reset_visible_proof_missing`
- `forward_only_speech_rule_not_proven`
- `source_lock_expression_mismatch`

Avoid vague blockers like:

- `voice not done`
- `audio blocked`
- `needs more work`

## Speed / quality rule

A fast path is allowed only when it increases clarity and reduces wasted reruns:

- collapse many WAVs to one current candidate,
- record the best next repair note,
- stop additional candidate churn until Eddie hears or sees the current best option,
- move to the next bounded visible-proof step only after the current gate actually passes.
