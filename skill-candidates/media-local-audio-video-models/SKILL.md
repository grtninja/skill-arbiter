---
name: media-local-audio-video-models
description: Free/local audio, speech, lipsync, foley, and music model routing for STARFRAME Media Workbench videos. Use when adding MMAudio, Wan S2V, MultiTalk, InfiniteTalk, MusicGen, Stable Audio, ACE-Step, PennyVoiceLab, ambient foley, dialogue, or music beds to local image-to-video projects.
---

# Media Local Audio Video Models

Use this skill to add sound to a finished or in-progress Media Workbench video while keeping the work local, private, and repeatable. The lanes are separate: foley/ambient, dialogue/lipsync, and music. Do not mix them into one uncontrolled generation pass.

## Route selection

1. **Ambient/foley for finished visuals:** Use MMAudio or ComfyUI-MMAudio first. Input is the accepted video plus a text prompt; output is a synchronized audio bed.
2. **Speech/lipsync:** Generate the voice line first with PennyVoiceLab or an approved local voice route, then use Wan2.2-S2V, WanSoundImageToVideo, MultiTalk, InfiniteTalk, MuseTalk, or LatentSync-class tooling to drive mouth/body motion.
3. **Music bed:** Use a free/local music model. Preferred candidates are MusicGen/AudioCraft for a stable local baseline, Stable Audio Open/Stable Audio 3 when license and local weights are accepted, or ACE-Step when a fast local music foundation model is installed.
4. **Final mix:** Keep ambience low, music lower than visual focus, and voice intelligible. Speaking clips are forward-only.

## Speaking clip rules

- No reversed dialogue.
- No boomeranged mouth movement with speech.
- A speaking shot plays forward and ends on its own clean keyframe.
- A follow-up silent/ambient clip starts from that clean ending keyframe and returns to the original keyframe of the voice shot if a loop/reset is required.
- Reverse legs get ambient/foley only.
- Run ASR or manual transcript QC before accepting a dialogue clip.

## Free/open model matrix

Use current-source checks before install or heavy download.

- **MMAudio:** video/text to synchronized audio; use for water, breath, room tone, cloth/body motion, and light scene foley.
- **ComfyUI-MMAudio:** Comfy custom nodes for MMAudio; models load from `ComfyUI\models\mmaudio`.
- **Wan2.2-S2V-14B / WanSoundImageToVideo:** image plus audio plus prompt to speech/video; high VRAM route, likely needs offload/FP8 or a dedicated lane.
- **MultiTalk:** audio-driven talking video, up to short clips; useful for expressive dialogue tests.
- **InfiniteTalk:** longer audio-driven image/video-to-video dubbing; stronger candidate for longer forward dialogue segments.
- **PennyVoiceLab:** local Penny voice source; use `af_penny` / Penny Velvet Ember for project dialogue unless Eddie chooses another route.
- **MusicGen / AudioCraft:** local text-to-music baseline; good first route for light romantic jazz piano.
- **Stable Audio Open / Stable Audio 3:** local audio/music candidate; check license and local terms before commercial or public use.
- **ACE-Step:** fast local music generation candidate; verify current weights, license, and GPU route before production.

## Workflow

1. Probe Windows-authoritative local services and Comfy nodes before claiming availability.
2. If nodes/models are missing, write an install/admission manifest instead of pretending the workflow is active.
3. Generate music and foley as separate WAV stems.
4. Normalize stems to a common sample rate, usually 48 kHz for final video.
5. Mix stems into the accepted video only after visual timing is final.
6. Preserve source WAVs, prompts, model route, license notes, loudness settings, and final mux receipt under the project receipts folder.

## Guardrails

- Keep all private media and voice assets local.
- Do not upload private clips/audio to cloud music or lipsync tools unless Eddie explicitly scopes that exact action.
- Do not make music louder than the subject or dialogue.
- Do not claim a model is installed from web research alone; live local node/model proof is required.
- Do not put receipts into the visible clip folder.

## Reference

Read `references/free-local-audio-models.md` before choosing a music, foley, or speech model for a project.
