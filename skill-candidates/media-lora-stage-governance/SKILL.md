---
name: media-lora-stage-governance
description: Create, update, validate, and enforce per-stage LoRA or adapter subsystems for STARFRAME Media Workbench image, keyframe, image-to-video, QC, continuity, voice, and final assembly pipelines. Use when Eddie asks for LoRA creation, every-stage adapters, training manifests, reference ingestion, generated keeper promotion, or when a media workflow lacks a required LoRA/similar conditioning subsystem.
---

# Media LoRA Stage Governance

Use this skill whenever a Media Workbench lane needs LoRA, adapter, embedding, ControlNet, IP-Adapter, face-lock, voice, or other stage-specific conditioning coverage. The job is not to merely note that no LoRA exists; create the missing candidate path, wire it to provenance, and block claims that a stage is fully covered until an executable artifact or approved equivalent exists.

## Required rule

For every serious Media Workbench project, maintain a stage coverage matrix. Each stage must have one of:

1. `executable_lora`: a local LoRA/checkpoint artifact with path, sha256, target model family, trigger words, and workflow node coverage.
2. `executable_adapter`: a non-LoRA equivalent such as IP-Adapter, ControlNet, reference-only face lock, MX3 face/pose gate, voice model, or style adapter with path/config/sha and workflow coverage.
3. `candidate_training_path`: a local-only manifest and training command path that can create the missing artifact.
4. `blocked_with_exact_reason`: concrete missing model/tool/data/resource blocker plus the next repair command.

Never leave a stage as “not found” without a candidate creation route.

## Stage matrix

Minimum stage names for Penny/Media projects:

- `stage0_source_intake_reference_classification`
- `stage1_still_generation_identity_style`
- `stage2_visual_qc_face_body_anatomy`
- `stage3_i2i_refinement_and_pose_variants`
- `stage4_keyframe_batching_motion_variants`
- `stage5_keyframe_qc_and_selection`
- `stage6_i2v_motion_continuity`
- `stage7_frame_extraction_bridge_gap_generation`
- `stage8_voice_tts_lipsync`
- `stage9_upscale_vfi_normalization`
- `stage10_final_assembly_operator_review`
- `stage11_training_feedback_loop`

Add project-specific stages when needed, but do not remove these defaults.

## Workflow

1. Confirm the media project root, accepted source image/video, current workflow/template, target model family, and output root.
2. Inventory local LoRA/adapter artifacts from Windows-visible Comfy model roots and repo-owned manifests. Record exact path, sha256, size, and model-family compatibility.
3. Build or update a stage coverage matrix under the project `99_receipts` or repo evidence root. Receipts are support evidence; visible media folders should keep only media assets.
4. For missing stages, create a local-only training candidate manifest using existing Media Workbench tools first:
   - `tools/build_penny_krea2_lora_dataset_manifest.py`
   - `tools/build_penny_krea2_lora_training_lease.py`
   - `tools/build_penny_krea2_lora_trainer_exporter_gate.py`
   - `tools/build_penny_krea2_stage6_wan_visual_ref_lora_manifest.py`
   - `tools/build_penny_krea2_wan_or_adapter_stage_coverage.py` when present
5. Keep reference classes separate: `approved_real_ref`, `generated_anchor`, `support_ref`, `reject_example`, `training_candidate`, `final_keeper`.
6. Do not train from generated or private references unless they are explicitly promoted through local provenance/QC. Keep all manifests local-only and gitignored when they include private paths.
7. Do not claim a “full LoRA” stage is active unless the executable workflow actually wires it or the equivalent adapter into the runnable graph.
8. If a workflow cannot load the LoRA directly, route an equivalent local adapter: IP-Adapter/reference image, ControlNet pose/depth, MX3 frame gate, face-lock model, or voice model. Mark it as `executable_adapter`, not `executable_lora`.
9. After any render, feed keepers/rejects back into `stage11_training_feedback_loop` with path, sha256, QC verdict, and downstream-use flag.

## MX3 every-frame continuity requirement

For video renders, every accepted or candidate clip must be eligible for frame-level continuity analysis. Use the repo MX3 tools when available:

- `tools/set_mx3_media_assist_mode.py --mode status|enable|restore`
- `tools/build_mx3_media_assist_inventory.py`
- `tools/run_penny_mx3_face_recognition_qc.py`

If MX3 frame analysis is unavailable, record `blocked_with_exact_reason` and still build deterministic frame extraction/contact sheets for manual visual QC. Do not pretend MX3 passed.

## Validation

Before reporting completion for this skill's work:

1. Run skill validation for this skill when it was changed.
2. Run or produce a stage coverage JSON for the active project.
3. Confirm missing LoRA stages have candidate training manifests or explicit adapter substitutes.
4. Confirm the next render candidate names the specific LoRA/adapter coverage it uses.
5. Record what is executable now versus what is candidate-only.

## Guardrails

- Keep private media and derived manifests local. Do not upload private media or training data.
- Do not silently train from raw private roots; use approved local manifests.
- Do not put JSON/MD clutter in Eddie's visible clip/keyframe review folders.
- Do not substitute this governance work for requested media output. It supports generation; it is not acceptance.
- Do not claim hidden or hosted tooling applied a local LoRA unless the runnable local workflow proves it.

## References

Read `references/stage-coverage-schema.md` when building or validating a coverage matrix.
Use `scripts/build_stage_lora_coverage.py` to generate a project coverage receipt.
