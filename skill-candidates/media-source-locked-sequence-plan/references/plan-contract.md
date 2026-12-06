# Media Source Locked Sequence Plan Contract

Use this reference when planning a future clip chain from a staged source image while another project is still active.

## Planning-only truth

- A sequence plan is not render permission.
- If the current active project is still P0, the future-project plan must keep execution blocked with exact inherited blockers.
- Good planning reduces wasted renders later; it does not count as accepted footage now.

## Beat contract

Each beat should answer:

1. What is the source dependency?
2. What visibly changes in this beat?
3. What would make this beat fail QC?
4. What exact accepted endpoint must seed the next beat?

Minimum fields:

```json
{
  "beat_id": "B00_present_pose",
  "role": "i2v_setup|i2v_continuation|hold_or_reset_branch|speech_branch|repair_branch",
  "source_dependency": "staged source image or accepted endpoint reference",
  "intent": "one sentence visible action goal",
  "motion_prompt": "prompt-ready continuation text",
  "target_duration_sec": 6,
  "acceptance": [
    "same subject/likeness",
    "same scene anchor at start",
    "motion is readable",
    "true accepted endpoint extracted before next beat"
  ],
  "handoff_rule": "how the next beat chooses its source"
}
```

## Inherited blocker contract

If the future project cannot run yet, keep exact blocker language:

- `current_project_final_output_not_operator_accepted`
- `current_project_repeatability_not_final_ready`
- `single_candidate_operator_playback_pending`
- `missing:<route_or_asset>`

Avoid vague blocker text like:

- `waiting on media`
- `blocked for now`
- `come back later`

## Quality lessons to preserve

- Do not plan sequence continuity around crossfades, yoyo, pingpong, or repeated starter frames.
- Do not assume “the model will probably connect this motion.” The sequence plan must state the accepted-endpoint chain.
- Keep speech beats forward-only and isolate reset clips as their own beats.
- If a future beat will need route admission, name it in blockers or downstream gates now.
