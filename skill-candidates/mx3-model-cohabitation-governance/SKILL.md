---
name: mx3-model-cohabitation-governance
description: Govern local model cohabitation across MX3/LLM lanes, GPU VRAM, Qwen image generation, and gaming/test workloads. Use when Eddie needs a small LLM kept hot beside Qwen Image/Comfy, when 27B reloads unexpectedly, when switching 9B/27B profiles, or when gaming and local AI must share hardware.
---

# MX3 Model Cohabitation Governance

Use this skill when the active problem is not simply "load a model" but keeping the right local models resident together without breaking Eddie's foreground workload.

## Core truths

1. Eddie's visible workload is the acceptance gate. Do not reload 27B or consume GPU memory when he needs to play/test a game or run Qwen Image.
2. Qwen Image generation is not Qwen Vision. A vision-capable 9B LLM can coexist as the driver, but it does not replace the Qwen Image diffusion/Comfy model lane.
3. The desired steady state for image work is: small/fast LLM hot for orchestration + Qwen Image/Comfy loaded for generation + enough free GPU/VRAM headroom for Eddie's foreground task.
4. LM Studio loaded-model panels are operator surfaces, not authoritative runtime contracts. Verify the actual model plane, hosted lane, and Comfy state separately.
5. If the UI selects 9B but the backend reloads 27B, treat that as model-switch contract drift, not user error.

## Required workflow

1. Capture the active user constraint: gaming, Qwen image, video, no-foreground, or dedicated model-test lane.
2. Inventory live models and memory from Windows-visible surfaces:
   - canonical PAIR-proxied model plane `http://127.0.0.1:1234/v1/models`, while MX3 `:9000` stays service-role-only,
   - hosted lane when relevant,
   - Comfy/Qwen listener and queued model state,
   - GPU/VRAM/process usage,
   - Control Center visible state if Eddie reports mismatch.
3. Choose the admitted LLM that satisfies Eddie's explicit model constraint and all orchestration capability and evidence gates:
   - prefer the staged 9B/vision-capable lane when image driving or gaming coexistence matters,
   - do not auto-restore 27B unless Eddie explicitly asks for the 27B hosted lane.
4. Verify the model switch through the real runtime-load path, not config-only UI state.
5. Reserve Qwen Image model memory before starting a generation comparison run.
6. Record a cohabitation verdict: `fits`, `fits_with_limits`, or `does_not_fit`, with evidence paths and next unload/load action.

## Failure rules

- If 27B reappears after a 9B selection, stop broad retries and inspect model-switch defaults, last-known-state restore, startup services, and Control Center profile persistence.
- If Qwen Image fails while the LLM is loaded, do not confuse it with Qwen Vision or multimodal projector state; inspect Comfy/Qwen diffusion model files and queue/runtime state.
- If feeder failure is the only degraded lane, do not collapse hosted/runtime/embedding service health into feeder health.
- If Eddie is watching video or playing, avoid foregrounding apps or screenshots; rely on logs, APIs, workstreams, and background probes.

## Companion skills

- `$repo-b-control-center-ops`
- `$repo-b-mx3-router-contracts`
- `$qwen-image-local-comfy`
- `$qwen-image-comfyui`
- `$local-compute-usage`
- `$media-workbench-worker-contracts`

## Output contract

A pass is not complete until it records:

- target LLM and model path/profile,
- Qwen Image/Comfy readiness and required model set,
- GPU/VRAM/process headroom evidence,
- whether 27B is unloaded or explicitly requested,
- runtime-switch proof from the authoritative endpoint,
- user-visible or artifact-visible acceptance gate.
