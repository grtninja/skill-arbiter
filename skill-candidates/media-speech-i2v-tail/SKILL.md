---
name: media-speech-i2v-tail
description: Build and QC forward-only speech/image-to-video tails for STARFRAME Media Workbench clips. Use when Eddie asks for a video character to speak from an accepted final keyframe, when fixing bad MuseTalk/LatentSync mouth blur, when adding a spoken Bubble Bath-style outro, when extracting a speech-end keyframe, or when generating the follow-up reset clip back to the source/loop frame.
---

# Media Speech I2V Tail

Use this skill for final-polish speech clips where the voice line must drive real mouth movement from the accepted video/keyframe. The successful reference route is the Bubble Bath MultiTalk clip:

`<media-output-root>\<project-id>\13_multitalk_speech_candidates\<accepted-speech-tail>.mp4`

## Core rule

Do **not** fake a speech tail by muxing audio over a smiling still, using a frozen-body mouth patch, or accepting blurry MuseTalk-style mouth smear. Generate speech with image/video conditioning from the true accepted keyframe and the selected calibrated voice audio.

## Required workflow

1. **Lock the source frame**
   - Use the true final/endpoint keyframe of the accepted visual master.
   - Do not use a random earlier still, contact sheet frame, or convenience crop.
2. **Lock the voice audio**
   - Use the selected calibrated Penny voice candidate for the line.
   - Reject chipmunk tone, robotic inflection, stale pitch variants, and wrong source audio.
3. **Build speech-I2V / S2V prompt**
   - Prefer the installed WanVideoWrapper MultiTalk/InfiniteTalk route when available.
   - Use local repo helper: `<media-workbench-root>\tools\build_media_multitalk_speech_i2v_api.py`.
   - Keep speech forward-only. Never reverse or boomerang mouth movement with dialogue.
4. **Render one bounded speech clip**
   - Keep it short enough to inspect and rerun.
   - Require natural lead-in: blink, breathe/draw breath, smile, then speak.
   - Require subtle body/eyes/hair/water/background motion; mouth-only movement is not realistic enough.
5. **Fold and QC the landed candidate**
   - Use `tools\fold_media_speech_i2v_candidate.py`.
   - Require full-frame, upper-face, mouth-region, waveform, and ffprobe evidence.
   - Visually inspect the actual MP4 before acceptance; receipts are support only.
6. **Repeat until pass**
   - If the output fails sync, mouth clarity, tone, or realism, rerun the same corrected route with a fresh seed.
   - Use `tools\build_media_speech_i2v_retry_candidate.py` for no-submit retry prep.
   - Do not fall back to MuseTalk blur, audio-only mux, or still-smile shortcuts.
7. **Extract speech-end keyframe after acceptance**
   - Extract the true final frame of the accepted spoken clip.
   - Save it in the project `09_speaking_reset_keyframes` folder.
8. **Generate reset follow-up**
   - The reset clip starts from the speech-end keyframe and returns to the original speech/source keyframe or loop frame.
   - Reset has no dialogue. Ambient/foley only.
9. **Assemble final tail**
   - Visual master -> forward speech clip -> non-speaking reset clip.
   - Verify no jump at master->speech or speech->reset boundaries.
   - For monitor loops, final frame must visually match the first/loop frame.

## Acceptance gates

Accept only when all are true:

- Source frame is the actual accepted final/endpoint frame.
- Audio is the selected calibrated voice line.
- Mouth movement visibly matches the spoken line.
- Face/mouth area is not blurry, smeared, or mask-flashing.
- Body/eyes/face/hair/environment have subtle realistic motion while speaking.
- Speech plays forward only.
- Candidate is reviewed as an MP4, not just via filenames or receipts.
- Speech-end keyframe and reset follow-up are prepared before final-loop promotion.

## Reject immediately

- Audio mux over a still or smiling clip.
- Frozen body with only mouth moving.
- MuseTalk/LatentSync-style blurry mouth patch used as final-quality output.
- Reversed or boomeranged speech.
- Wrong keyframe source.
- Wrong voice, chipmunk tone, robotic inflection, or stale audio.
- Missing audio stream, missing video stream, or wrong-scale output.

## Useful repo tools

Run from `<media-workbench-root>`:

- `python tools\build_media_multitalk_speech_i2v_api.py`
- `python tools\fold_media_speech_i2v_candidate.py --timeout-s 10`
- `python tools\build_media_speech_i2v_retry_candidate.py`
- `python tools\build_media_worker_eta_preview_status.py --port 8003 --port 8004 --port 8005 --port 8001 --output-root <project-root> --json-out <project-root>\99_receipts\BUBBLE_BATH_WORKER_ETA_PREVIEW_STATUS_CURRENT.json`
- `python tools\build_media_project_next_action_queue.py`

## Reference

For the concrete successful Bubble Bath route, read `references/bubble-bath-multitalk-success.md`.
