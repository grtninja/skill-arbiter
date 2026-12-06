# Media audio route admission lane matrix

## Lane purpose

- `speech_lipsync`: image/keyframe plus audio-driven visible mouth motion
- `foley_ambience`: water, room tone, movement, breath, local ambience
- `music_or_sfx`: instrumental bed or additional SFX routes
- `mix_mux`: repo-owned final stem mix and mux after visual timing is accepted

## Required lane fields

- `first_action`
- `first_route_id`
- `first_status`
- `smoke_allowed`
- `missing_asset_labels`
- `missing_asset_paths_windows`
- `present_asset_labels`
- `next_owner_step`

## Admission interpretation

- `ready_for_smoke_or_license_verify`: route can advance to a tiny bounded smoke or license confirmation
- `owner_install_or_model_admission_required`: exact repo/model assets are still missing
- `owner_license_admission_required`: route also has a license gate before use

## Anti-vagueness rule

If one lane is ready, do not describe the whole audio stack as generically blocked.

Bad:
- `no_free_local_audio_or_music_route_detected`

Good:
- `foley_ambience ready_for_smoke_or_license_verify via admit_mmaudio_comfy_foley`
- `music_or_sfx blocked on missing:audiocraft_repo, missing:comfy_musicgen_models`

## Quality rule

Speech, foley, and music are distinct lanes. A route becoming ready does not prove final media quality; it only proves the lane can advance.
