---
name: "local-ai-gpu-vram-governor"
metadata:
  author: "grtninja"
  canonical_source: "https://github.com/grtninja/skill-arbiter"
description: "Observe and govern Windows GPU/VRAM capacity for an operator-selected local route without selecting, auto-loading, or silently replacing models."
---

# Local AI GPU / VRAM Governor

Use this skill when a STARFRAME lane starts, stops, benchmarks, or routes local AI agents, local LLM servers, MX3/MemryX surfaces, LM Studio, Ollama, llama.cpp, vLLM, Comfy/Qwen, or cloud-based AI agents that call local hardware through PC Control, MCP, or loopback APIs.

The goal is not merely "local-first". The goal is **GPU/VRAM-first, RAM/CPU-bounded, user-foreground-safe execution for the operator-selected route**.

## Operator-selection-first routing contract

This skill supplies resource evidence only. It does not choose a model, force a
local-first substitution, or load/unload a model just because capacity exists.

- Support an explicitly selected hosted route, one large local model, or a selected
  member of a multiple-local-model catalog.
- Record `workstation_mode`, selected model/route, residency, lease, VRAM margin,
  current GPU/CPU/RAM load, and foreground workload impact.
- `gaming-safe` and `low-vram` preserve headroom. An incompatible selected local
  route becomes `selected_route_blocked`; no other model is silently chosen.
- Do not encode 3x 9B residency, a fixed GPU topology, fixed worker count, or an
  automatic load/unload policy. Model residency changes require their own approved
  runtime lane.
- Missing operator selection is a selection-contract failure. A selected route with
  insufficient resources is an evidence-backed capacity blocker, not a routing
  decision by this skill.

## Owns

- Capturing before/after RAM, CPU, GPU utilization, VRAM, `vmmemWSL`, protected listeners, visible windows, and top working sets for repo-app startup and local model work.
- Preventing hidden CPU/RAM model loads when a GPU/VRAM-backed lane is expected.
- Keeping Space Engineers / foreground gaming modes clear of accidental hosted-model, WSL, or watcher autostart pressure.
- Routing cloud AI agents through local tools only when a local GPU/MX3/VRAM lane is explicitly admitted and visible to the operator.
- Enforcing model unload/TTL/keep-alive contracts for LM Studio, Ollama, llama.cpp, and vLLM style runtimes.
- Recording path-safe, private-safe evidence that a local agent used the intended hardware lane.

## Does not own

- Closing user browser tabs, videos, Steam, games, or unrelated foreground apps.
- Shutting down WSL from inside an active Codex/WSL-hosted session without an explicit handoff and operator acceptance.
- Starting large hosted LLM lanes by default during gaming-safe five-app bring-up.
- Treating backend listeners as acceptance without visible app and route evidence.
- Treating CPU offload as a win unless it is explicitly budgeted and measured.

## Workflow

1. Classify the workstation mode: `active-work`, `gaming-safe`, `heavy-local-ai`, or `bench`.
2. Capture a pre-action hardware snapshot:
   - physical RAM free/used and top working sets,
   - CPU load,
   - `vmmemWSL` working set,
   - protected listener owners for STARFRAME ports,
   - visible user/operator windows,
   - NVIDIA VRAM via `nvidia-smi` when available,
   - Windows GPU adapter counters for NVIDIA/AMD/desktop surfaces.
3. Classify running processes into `keep`, `repo-app`, `model-lane`, `watcher`, `user-foreground`, `suspect-but-verify`, and `kill-only-if-proven-orphaned` buckets.
4. For local model lanes, require a launch contract before starting anything heavy:
   - model/runtime name,
   - expected backend (`CUDA`, `HIP`, `Vulkan`, `DirectML`, `MX3`, or explicit CPU fallback),
   - target GPU UUID/device order,
   - VRAM estimate and free-VRAM margin,
   - context length / parallel slots / KV cache budget,
   - unload TTL or keep-alive policy,
   - RAM ceiling and CPU-thread ceiling,
   - foreground workload preservation rule.
5. In `gaming-safe` mode, block large hosted-model autostart (`:2337` class), block unbounded WSL growth, keep only required repo-app/listener surfaces, and prefer lightweight `:2236` embedding only when required.
6. For LM Studio, use `lms load --estimate-only` before load, prefer `--gpu max` or an explicit fraction, set `--ttl`, and use `lms unload --all` or a specific unload before killing the GUI.
7. For Ollama, set `keep_alive` intentionally; use `0` to unload immediately after a request when the task does not require residency; use GPU selection env vars by UUID when supported.
8. For llama.cpp, run `--list-devices` first, prefer `--n-gpu-layers all/999` only when VRAM margin proves it fits, use `--device`, `--split-mode`, `--tensor-split`, `--ctx-size`, `--parallel`, and KV cache type controls as measured levers instead of accepting CPU/RAM spill silently.
9. For vLLM, set `gpu_memory_utilization` and KV/offload parameters deliberately. CPU offload must be recorded as a RAM/PCIe tradeoff, not hidden as "GPU mode".
10. For WSL, prefer Windows-native app/runtime paths for STARFRAME private repo work. If WSL is needed for Codex/tool compatibility, keep it budgeted, use `.wslconfig` candidates for memory/processors/autoMemoryReclaim only after operator approval, and never use `wsl --shutdown` mid-session without a handoff because it can crash the active Codex host.
11. For cloud AI using local hardware, expose only narrow PC Control/MCP tools with human-visible tool lists, path/secret redaction, local-loopback URLs, bounded queues, and hardware telemetry; do not let a cloud agent discover raw local files, tokens, or unbounded shell execution just to reach a GPU.
12. Capture the post-action hardware snapshot and compute deltas. If RAM/CPU got worse without useful GPU/VRAM work, fail the lane and repair the launcher/watcher policy before continuing.

## Bounded secondary compactor lane

When the operator explicitly selects a second local model for compaction,
continuity, or review, keep the contract host-agnostic and inventory-driven:

- bind both roles to a measured `<HOST_PROFILE_ID>`, explicit model ids,
  endpoints, GPU/resource leases, and simultaneous-load evidence;
- send only the selected source range plus required facts and open tasks;
- one source hash may produce at most one atomic checkpoint, and a repeated
  request for the same hash must not call the model again;
- enforce per-checkpoint and total storage quotas, zero writes while idle, and
  no raw hidden reasoning in checkpoint or metric logs;
- do not mirror streamed tokens or rewrite a full conversation on each token;
- never let model agreement, compaction, or a secondary lane expand authority;
- if the runtime cannot prove independent placement or acceptable main-lane
  throughput, block the selected secondary route rather than hard-coding a
  workstation GPU topology or starting another heavyweight copy.

## Acceptance evidence

A hardware-governed local AI lane is accepted only when all of these are present:

```json
{
  "workstation_mode": "gaming-safe|active-work|heavy-local-ai|bench",
  "pre_snapshot": "path-safe evidence id",
  "post_snapshot": "path-safe evidence id",
  "ram_delta_gb": 0.0,
  "cpu_load_peak_percent": 0,
  "nvidia_vram_used_mb_by_gpu": [],
  "amd_adapter_usage_mb": [],
  "vmmem_wsl_mb": 0,
  "model_lane_autostart_blocked": true,
  "model_unload_or_ttl_proven": true,
  "foreground_user_apps_touched": false,
  "visible_repo_apps_accepted": true,
  "local_hardware_route_proven": true,
  "path_secret_leak_check": "passed"
}
```

## Failure triggers

- A repo startup script launches `llama-server`, LM Studio model residency, vLLM, Ollama, Comfy/Qwen, or WSL-heavy work without a declared mode and resource budget.
- A cleanup pass touches user browser/video/game windows instead of Codex-owned stale helpers or model lanes.
- `vmmemWSL` grows without a named active task and no reclaim/cap plan.
- `nvidia-smi` or Windows GPU counters show no GPU work while RAM/CPU rise for local inference.
- A cloud AI agent can trigger unbounded shell/model starts instead of admitted local hardware tools.

## Official reference anchors

- Microsoft WSL `.wslconfig`: memory, processors, `autoMemoryReclaim`, and `wsl --shutdown` semantics.
- NVIDIA CUDA on WSL: WSL support/limitations and limited `nvidia-smi` feature set.
- LM Studio CLI: `lms load`, `--gpu`, `--ttl`, `--estimate-only`, and `lms unload`.
- Ollama API/hardware support: `keep_alive`, GPU support, and GPU selection.
- llama.cpp multi-GPU/server docs: `--list-devices`, `--n-gpu-layers`, `--split-mode`, `--tensor-split`, `--ctx-size`, `--parallel`, and KV cache controls.
- vLLM engine args: GPU memory utilization, KV/offload, and CPU offload tradeoffs.
- Model Context Protocol tools spec: cloud/host agents may call tools, but tool exposure must remain visible, bounded, and human-governed.

## Loopback

If a lane is unresolved, blocked, or ambiguous:

1. Freeze new model starts.
2. Capture current hardware/process/listener evidence.
3. Re-route through `skill-hub`, `local-compute-usage`, `heterogeneous-stack-validation`, and the repo-specific hardware skill.
4. Resume only after the next action has a resource budget and visible acceptance gate.
