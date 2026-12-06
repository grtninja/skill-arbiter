# Bubble Bath MultiTalk speech-I2V success reference

This reference records the first accepted STARFRAME Media Workbench speech-I2V tail that solved the prior failure mode: the clip needed actual mouth movement and a real voice line from the final keyframe, not a smiling still with audio.

## Accepted output

- Candidate MP4: `<media-output-root>\<project-id>\13_multitalk_speech_candidates\<accepted-speech-tail>.mp4`
- Prompt ID: `4326cb13-edba-471a-bff6-8bdab26d71e3`
- Worker: `8003 / RTX 5060 Ti`
- Line: `I just love bubble-baths.`
- Dimensions/fps/duration: `464x848`, `25 fps`, `81 frames`, `3.24s`

## Inputs

- True final keyframe source: `<media-output-root>\<project-id>\09_speaking_reset_keyframes\<true-final-frame>.png`
- Selected voice audio: `<media-output-root>\<project-id>\08_audio_outputs\<selected-calibrated-voice>.wav`
- Prepared Comfy input audio: `STARFRAME_BUBBLE_BATH_SPEECH_I2V/BUBBLE_BATH_LINE_I_JUST_LOVE_BUBBLE_BATHS_V7_LEAD045_TRAIL035.wav`

## Route details

- Node family: WanVideoWrapper MultiTalk/InfiniteTalk.
- API builder: `<media-workbench-root>\tools\build_media_multitalk_speech_i2v_api.py`.
- Core node: `WanVideoImageToVideoMultiTalk`, mode `infinitetalk`.
- Audio embeds: `MultiTalkWav2VecEmbeds` with selected V7 audio.
- Model loader: `WanVideoModelLoader` with `I2V\Wan2_1-I2V-14B-480p_fp8_e4m3fn_scaled_KJ.safetensors` and InfiniteTalk model.
- Text route: native Comfy `CLIPLoader` + `CLIPTextEncode` + `WanVideoTextEmbedBridge`.
- Save route: `VHS_VideoCombine` with audio attached, `pingpong=false`.

## Prompt intent

Positive prompt required the same woman, same bubble bath, same lighting, eye contact, breath/blink/smile, and natural mouth movement matched to the voice audio, with subtle shoulders/hair/water/bubbles motion.

Negative prompt rejected blurred mouth, smeared lips, mouth mask, frozen body, no lip movement, no audio sync, face drift, bad hands, camera shake, text, subtitles, watermark, and low quality.

## QC artifacts

- Fold packet: `<media-output-root>\<project-id>\99_receipts\<speech-tail-fold>.json`
- Operator review packet: `<media-output-root>\<project-id>\99_receipts\<speech-tail-operator-review>.json`
- Full contact sheet: `<media-output-root>\<project-id>\13_multitalk_speech_candidates\qc\<full-contact-sheet>.jpg`
- Mouth contact sheet: `<media-output-root>\<project-id>\13_multitalk_speech_candidates\qc\<mouth-contact-sheet>.jpg`

## Critical lesson

This route worked because it animated the accepted endpoint with audio-conditioned image-to-video. Do not revert to audio mux, still-image mouth patches, or generic lip-sync that blurs the mouth.
