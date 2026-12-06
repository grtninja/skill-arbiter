# Stage6 First Fixture

Treat this as the first fixture for operator-intent consistency in media continuation lanes.

## Governing loop

1. Generate the next clip.
2. Visually QC the actual clip output.
3. Extract the true last accepted keyframe or accepted midframe from the generated clip.
4. Use that accepted frame as the source for the next clip.
5. Repeat until the requested sequence is materially complete.

## Fail classes

The operator-intent gate fails when any of these appear as the claimed final output:

- yoyo or pingpong loop instead of true continuation;
- crossfade that hides missing motion;
- repeated starter frame treated as progress;
- summary, receipt, or prompt draft presented in place of new continuation footage;
- support-positive still presented as proof of completed video continuity.

## Speed and quality lesson

This fixture improves both speed and quality:

- speed: fail fast on wrong output class instead of burning more GPU cycles polishing a proxy artifact;
- quality: keep source-lock and motion continuity tied to the true last accepted frame rather than a workaround.

## Required Stage6 packet fields

- `clip_output_id`
- `accepted_frame_id`
- `accepted_frame_role`: `true_last_frame|accepted_midframe`
- `next_source_id`
- `proxy_failure`
- `proxy_artifact_subclasses`
- `visible_proof_state`
- `repair_route`
