---
name: media-clip-chain-polish
description: Repeatable Media Workbench clip-chain polishing for image-to-video projects. Use when Eddie asks to turn cherry-picked stills or generated clips into long polished videos, boomerangs, frame-hold pauses, exact keyframe joins, speed normalization, UHD/60fps masters, frame-skip repair, or to replicate the successful Bubble Bath workflow on another image set.
---

# Media Clip Chain Polish

Use this skill to turn a strong source image and generated I2V clips into a real operator-visible video artifact. The proven pattern is the Bubble Bath recovery: exact-frame recipe, forward/reverse boomerang legs, blink/breath holds, duplicate-frame slowdowns, explicit join-frame validation, UHD/60fps normalization, and a repeatable receipt.

## Core contract

1. Treat the newest operator edit note as the production contract.
2. Do not substitute dashboards, receipts, contact sheets, or filenames for actual visual review.
3. Use one locked canvas, one fps target, and one visible work folder per project.
4. Build from accepted clip segments only. A generated clip is not accepted until visual review confirms no bad drift, wrong scale, blur, missing frames, or obvious yoyo.
5. Repair frame jumps by selecting exact source frame ranges or generating missing bridge frames. Do not hide skips with crossfades.
6. When slowing motion, duplicate extracted frames in place or rerender the segment; do not use vague playback-speed filters that leave cadence uneven.
7. Keep speaking clips forward-only. A voice shot ends on its own clean keyframe; a follow-up clip starts from that keyframe and returns to the voice-shot origin keyframe.

## End-frame-to-end-frame generation loop

For new projects, use the exact production loop:

1. Generate the first accepted clip from the staged source or an approved keyframe.
2. Visually QC the full clip.
3. Extract the true last accepted frame, not just the file's final frame if the ending drifts.
4. Use that extracted frame as the next I2V source.
5. Repeat until the story/action beat is complete.
6. If a join skips, generate a missing bridge keyframe or bridge clip.
7. Only assemble accepted segments; final assembly aligns the generated sequence, it does not invent missing motion.

## Bubble Bath repeatable pattern

Use this pattern when a new cherry-picked image should become a 60fps model-style clip chain:

1. Stage source into a dedicated project root under the Comfy output folder.
2. Generate one or more short tests first, then promote only the best test clips into the source set.
3. For each accepted clip, create a forward leg, a short blink/breath still hold, a reverse leg when the shot is meant to boomerang, then another hold before the next action.
4. For turn/showoff chains, order the beats naturally: turn away, hold, perform the showoff/action, hold, reverse that action, hold, turn forward, hold.
5. If the next clip starts at the wrong pose, trim the previous clip to the exact keyframe that matches the next start; if no exact frame exists, regenerate the missing keyframe/bridge.
6. Slow fast segments by increasing frame count, then conform the full chain to true 60fps.
7. Build a review MP4 before the UHD master; inspect the problem seconds, not just contact cards.
8. Upscale only after the chain timing and joins are accepted.

## Required artifacts

For every serious chain, create or update:

- a recipe JSON with source clips, exact start/end frame ranges, hold durations, reverse-leg rules, duplicate-frame factors, output fps, and canvas;
- a visible review clip next to the work folder;
- a final mastered MP4 only after the review clip passes;
- a hidden receipt with sha256, duration, frame count, canvas, fps, and known remaining issues.

## Repo tools

Prefer these Media Workbench tools when available:

- `<media-workbench-root>\tools\rebuild_media_chain_from_recipe.py` for exact-frame rebuilds, duplicate-frame slowdowns, review clips, UHD masters, and blur metrics.
- `<media-workbench-root>\tools\build_bubble_boomerang_package.py` for simple approved forward/reverse boomerang GIF/MP4 packages.
- `<media-workbench-root>\tools\init_cherry_pick_i2v_project.py` for staging a new cherry-picked source and writing the first project manifest.

## QC checklist

Inspect actual video playback around every join. Reject or repair:

- visible frame jumps or missing in-between frames;
- wrong start keyframe for the next segment;
- obvious pingpong/yoyo unless Eddie explicitly accepts it;
- wrong scale, black borders, mismatched fps, or non-UHD final size;
- over-fast segments inside an otherwise slow chain;
- blur spikes or soft frames that persist beyond a few frames;
- clutter in visible media folders.

## Handoff

Report exact Windows paths for review clips, final clips, recipe JSON, and receipts. If the next action is generation, name the exact source keyframe and intended beat before queueing.

## Reference

Read `references/bubble-bath-success-recipe.md` when replicating the Bubble Bath method on new cherry-picked images.
