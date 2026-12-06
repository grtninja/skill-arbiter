---
name: media-comfy-desktop-recovery
description: Recover or validate Comfy Desktop, ComfyUI Electron, and Krea2 worker
  launch/attach/switch state without disrupting active media generations. Use when
  Comfy Desktop attach fails, launch arguments drift, correct switches must be restored,
  worker generation continues while desktop UI is blocked, or a candidate recovery
  packet is needed for Media Workbench imagegen lanes.
---

# Media Comfy Desktop Recovery

Use this skill when the media stack has Comfy Desktop or ComfyUI Electron drift but active generation state must be preserved. Desktop recovery is not permission to reset workers; the lane should distinguish UI attach blockers from real generation blockers and keep output production moving when worker submit is still safe.

## Recovery Workflow

1. Capture pre-state from existing local evidence: active worker queue status, active-project priority, prompt ids, worker ports, Comfy Desktop launch args, last-session file, workflow path, output mirror state, and current blocker text.
2. Classify the blocker:
   - `desktop_attach_blocker`: UI attach or Desktop shell problem; worker submit may remain valid.
   - `launch_arg_drift`: launch switches or persisted args differ from the known-good candidate.
   - `workflow_path_drift`: worker points at stale or wrong API workflow.
   - `generation_blocker`: queue route, workflow, model, or GPU lease prevents submit.
3. Preserve active jobs. If any worker queue is active, write the candidate recovery plan and defer disruptive changes until the queue is idle.
4. Validate correct switches and workflow API paths with read-only or low-load probes first.
5. If the queue shows a future project trying to advance while the active project still lacks operator acceptance, classify it as `project_priority_blocker` and preserve Bubble Bath-like current-project-first gating instead of treating the UI issue as permission to advance the easier lane.
6. For high-impact decisions such as desktop quarantine, broad routing away from local Comfy/Krea2 recovery, or durable changes to shared launch arguments and attach paths, capture GuardianTrace evidence and require MetaRanker consensus before making the decision durable.
7. Apply only candidate-first, reversible recovery files: backup the touched file, write the new candidate, record diff/hash, and avoid broad app restarts unless the active lane explicitly requests them.
8. After a safe recovery, prove the intended surface: Desktop attach when the UI is the target; worker queue/submit readiness when generation is the target.
9. Handoff remaining blockers with exact file/check/route name rather than generic desktop-broken language.

## Speed/Quality Interaction

- A Desktop attach blocker is not automatically a generation blocker. If leased workers are healthy, route generation through `$media-krea2-worker-lease` while the UI recovery stays candidate-first.
- Queue/UI recovery must preserve current-project-first ordering: a recovered desktop must not silently unlock future-project execution ahead of an unaccepted active project.
- Correct switches and API workflow paths are quality controls: wrong switches can produce cropped, repeated, or route-wrong outputs even when the queue completes.
- Keep prompt patches and workflow changes paired with output-anchor QC so launch recovery does not hide quality regressions.

## Required Receipt

```json
{
  "skill": "media-comfy-desktop-recovery",
  "blocker_class": "desktop_attach_blocker|launch_arg_drift|workflow_path_drift|generation_blocker|project_priority_blocker",
  "active_jobs_preserved": true,
  "candidate_files": [],
  "backups": [],
  "validation": [],
  "worker_generation_allowed": true,
  "desktop_attach_status": "ready|blocked|not_target",
  "next_route": "media-krea2-worker-lease|media-output-anchor-qc|exact blocker"
}
```

## Guardrails

- Do not restart, clear, kill, or detach active Comfy/Krea2 workers as a first response.
- Do not treat desktop recovery as permission to bypass active-project acceptance gates or worker-lease queue discipline.
- Do not touch visible foreground windows when a hidden/guarded or read-only route can provide the evidence.
- Do not treat a Desktop-ready state as media-output quality acceptance.
- Keep all private media, prompts, app session files, and generated outputs inside Eddie's local enclave.
- If a Windows helper is needed, use an existing hidden/no-window guard and a timeout; otherwise write a blocker packet and defer.

## Companion Skills

- `$media-krea2-worker-lease`
- `$media-output-anchor-qc`
- `$media-workbench-desktop-ops`
- `$qwen-image-comfyui`
- `$local-ai-gpu-vram-governor`
