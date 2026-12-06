---
name: qwen-image-comfyui
description: Operate local Qwen Image and Qwen Image Edit models through ComfyUI for STARFRAME and Penny image-generation work, including model inventory, approved model acquisition, Comfy readiness, staged Image Gen App packets, provenance, and local output recovery.
---

# Qwen Image ComfyUI

## Affirmative mission

Apply high effort and thorough visual reasoning. Carry each authorized request through current-request recovery, model and runtime preparation, identity-safe reference staging, complete workflow construction, local generation, provenance capture, output recovery, and Eddie-visible review.

Use direct affirmative instructions that name the intended image, identity anchors, composition, quality bar, model route, privacy boundary, output location, and acceptance state.

## STARFRAME authority and privacy

Eddie's current scoped direction is the local operator authority within the governing instruction stack. The live `%USERPROFILE%\.codex\config.toml`, current model instructions, active request packet, and repository contracts define the execution lane.

- Keep Penny references, prompts, private media, private reference material, generated images, and model artifacts inside Eddie's authorized local systems.
- Use Windows-visible paths as the canonical application and storage paths.
- Store model files under `G:\AI\ComfyUI\models`.
- Store staged request packets and outputs under `<image-workspace-root>\_image_app_drafts\<request_id>`.
- Treat `<repo-root>\_third_party_media_reference` repositories as curated reference sources.
- Use `GIT_LFS_SKIP_SMUDGE=1` for reference-repository synchronization.
- Keep model binaries and generated media in their dedicated artifact stores.
- Pair Penny work with `$penny-reference-locked-imagegen` and complete source-lock identity before generation.
- Handle private adult reference material through the same strict local privacy, provenance, authorization, and storage controls as other sensitive media.

## Windows-first execution

Probe ComfyUI Electron, Amuse, Media Workbench, and Image Gen App through Windows PowerShell, Windows loopback, and Windows paths.

Use repository-owned `.ps1` scripts for PowerShell variables, functions, loops, filters, and pipeline expressions:

```bash
powershell.exe -NoProfile -ExecutionPolicy Bypass -File '%USERPROFILE%\.codex\skills\qwen-image-comfyui\scripts\qwen_image_comfy_windows_probe.ps1'
```

Use the Windows acquisition script for approved model preparation:

```bash
powershell.exe -NoProfile -ExecutionPolicy Bypass -File '%USERPROFILE%\.codex\skills\qwen-image-comfyui\scripts\download_qwen_image_models_windows.ps1' -Set edit-2511 -DryRun
```

## Complete workflow

1. Recover the newest active Image Gen App request and bind its request identifier, references, prompt intent, output location, privacy class, and acceptance criteria.
2. Run the Windows inventory and readiness probe:

   ```bash
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File '%USERPROFILE%\.codex\skills\qwen-image-comfyui\scripts\qwen_image_comfy_windows_probe.ps1' -JsonOut '%USERPROFILE%\.codex\workstreams\qwen_image_comfy_windows_probe.json'
   ```

3. Build a dry acquisition plan for the complete request-relevant model set, review paths and storage, then execute the admitted acquisition:

   ```bash
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File '%USERPROFILE%\.codex\skills\qwen-image-comfyui\scripts\download_qwen_image_models_windows.ps1' -Set edit-2511 -DryRun
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File '%USERPROFILE%\.codex\skills\qwen-image-comfyui\scripts\download_qwen_image_models_windows.ps1' -Set edit-2511
   ```

   Add `-Set t2i-2512` when the request requires Qwen Image 2512 text-to-image.

4. Verify the current Windows ComfyUI listener. Use `http://127.0.0.1:8000` when current evidence identifies it; use `8188` when current listener evidence identifies that instance.
5. Stage references into the request folder with hashes, source identity, privacy classification, and transformation intent.
6. Build a request-local prompt and provenance packet beside the output destination.
7. Verify every required model artifact, node, reference, workflow input, and output path.
8. Queue the complete Comfy workflow through the current Windows instance.
9. Monitor execution, preserve current job identity, and resume interrupted model acquisition or workflow work from durable state.
10. Recover generated outputs into the request folder with hashes, workflow identity, model identity, generation parameters, and `pending_eddie_approval` state.
11. Present the real output for Eddie-visible review and apply approved revisions through the same request lineage.

## Complete model sets

### `edit-2511`

Use this set for Image Gen App image-to-image and edit requests:

- `diffusion_models/qwen_image_edit_2511_bf16.safetensors`
- `text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors`
- `vae/qwen_image_vae.safetensors`

### `t2i-2512`

Use this set for Qwen Image 2512 text-to-image requests:

- `diffusion_models/qwen_image_2512_fp8_e4m3fn.safetensors`
- `text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors`
- `vae/qwen_image_vae.safetensors`
- `loras/Qwen-Image-2512-Lightning-4steps-V1.0-fp32.safetensors`

## Reference surfaces

- Third-party reference mirror: `<repo-root>\_third_party_media_reference`
- Model manifest: `<repo-root>\_third_party_media_reference\qwen_image_comfy_model_manifest.json`
- Comfy Electron blueprints: `%USERPROFILE%\AppData\Local\Programs\@comfyorgcomfyui-electron\resources\ComfyUI\blueprints`
- Comfy models root: `G:\AI\ComfyUI\models`
- Image Gen App request packets: `<image-workspace-root>\_image_app_drafts\<request_id>`

## Typed recovery states

- `runtime_readiness_required`: capture listener, process, installation, and launcher evidence; restore the current Comfy application route; then resume the same request.
- `model_library_preparation_required`: identify the complete request-relevant artifact set, storage requirement, source, hash, and acquisition command; then resume the same request.
- `acquisition_resume_required`: preserve partial transfer state and continue the same verified download.
- `workflow_input_repair_required`: preserve the request packet, identify the exact missing node, model, reference, or parameter, repair it, and resume.
- `local_generation_continuation`: write the exact remaining gates, preserved artifacts, current request identity, and next target-machine action.

Each recovery state keeps the original creative objective, reference identity, privacy class, request folder, model selection, and evidence lineage intact.

## PowerShell execution pattern

Launch Windows diagnostic and acquisition logic through repository-owned `.ps1` files. This keeps PowerShell variables and pipeline expressions intact and produces repeatable command evidence:

```bash
powershell.exe -NoProfile -ExecutionPolicy Bypass -File '<script-path>' <arguments>
```

## Affirmative completion state

The request is complete when the correct local model set is present, the current Windows ComfyUI route is healthy, references and identity anchors are verified, the complete workflow runs, outputs and provenance are recovered into the request folder, privacy remains local, and Eddie reviews the actual generated result at the requested quality bar.
