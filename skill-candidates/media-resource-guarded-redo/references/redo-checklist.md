# Media resource-guarded redo checklist

## Pre-submit guard

- true accepted endpoint or accepted midframe identified
- rejected candidate and rejection reasons captured
- repair mode chosen
- target worker named
- queue running count is zero
- queue pending count is zero
- single bounded attempt only
- fresh resource/VRAM/commit evidence captured

## Repair mode choices

- `full_segment_redo`
- `forward_only_speech_redo`
- `reset_clip_from_speech_end`
- `midpoint_generation_only`

## Promote to full segment when

- patchiness is still visible
- spoken motion is not fluid
- multiple midpoint repairs would accumulate
- operator explicitly rejects the current candidate as not good enough

## Post-submit guard

- landed output path recorded
- playback QC required
- no readiness claim until playback QC passes
- no next segment or new project until the active segment gate is satisfied
