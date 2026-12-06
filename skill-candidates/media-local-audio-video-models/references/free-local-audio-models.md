# Free/local audio model reference

Current preferred routes for STARFRAME Media Workbench audio:

- MMAudio / ComfyUI-MMAudio: synchronized video/text-to-audio foley and ambience.
- PennyVoiceLab: local Penny dialogue generation, then adapter processing.
- Wan2.2-S2V / WanSoundImageToVideo: audio-driven image-to-video for forward speaking shots.
- MultiTalk / InfiniteTalk: audio-driven lipsync/talking-body tests and longer dubbing candidates.
- MusicGen / AudioCraft: local text-to-music baseline for instrumental music beds.
- Stable Audio Open / Stable Audio 3: local audio/music candidate; license-gated and terms must be recorded.
- ACE-Step: fast local music generation candidate; verify weights/license/GPU route before production.

Default Bubble Bath music prompt:

`soft romantic jazz piano, intimate lounge, slow tempo, warm room tone, gentle sparse chords, no drums, no vocals, understated, cinematic, loopable, 104 seconds`

Mixing rule:

Keep music low under the scene. If dialogue is present, duck music under the dialogue. If the scene is mostly visual, use quiet water/room-tone foley plus very light piano, not a busy song.
