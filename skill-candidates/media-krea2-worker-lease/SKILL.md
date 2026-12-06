---
name: media-krea2-worker-lease
description: Govern local Krea2/Comfy media-generation throughput by selecting an
  idle leased worker lane, preserving active queues, using fresh VRAM/model-lane evidence,
  submitting one bounded job, syncing outputs copy-only, and recording speed/quality
  receipts. Use for Media Workbench, Krea2, ComfyUI, Qwen image, worker ports 8003/8004/8005,
  prompt-body queues, output mirroring, or multi-worker imagegen scheduling.
---

# Media Krea2 Worker Lease

Use this skill when the media lane needs faster output without disturbing active generations or Eddie's foreground work. The goal is governed local-compute throughput: use admitted local Comfy/Krea2 workers deliberately, keep queue truth visible, and turn every generation into a resumable artifact.

## Worker Lease Workflow

1. Read the newest media workstream packet that names active workers, ready prompt bodies, queue state, active-project priority, and VRAM/model-lane lease state.
2. Classify worker lanes before any submit:
   - `8000`: inspection/control surface unless the active packet explicitly says otherwise.
   - `8003` and `8004`: production workers only when idle or freshly leased.
   - `8005`: preserve visible/operator lane unless its current status proves it is idle and Eddie or the media owner routes it.
3. Treat a worker as admissible only when the lease evidence names: worker id, loopback URL, prompt body path or sanitized id, workflow API path, queue depth, VRAM/model-lane state, budget, and stop condition.
4. Submit at most one job per lease. If another job is active, stage the next prompt body and write `blocked_active_worker` rather than clearing or cancelling the queue.
5. Respect the current-project-first gate. If the next prompt body targets a future project while the active project is still awaiting operator acceptance, write `blocked_project_priority` and preserve the queue order instead of advancing the easier lane.
6. For high-impact routing decisions such as worker quarantine, broad routing away from local worker leases, or cross-project priority overrides, capture GuardianTrace evidence and require MetaRanker consensus before making the decision durable.
7. Keep prompt bodies ready-to-submit: one file per scene/outfit/purpose, deterministic filename, target worker preference, seed/size/workflow, source anchor ids, and expected QC gates.
8. After completion, copy outputs to the Windows-visible review mirror without deleting, moving, or rewriting the source output folder.
9. Update the queue status packet with prompt id, worker, start/finish time, copied output paths, hashes if available, and the next queued prompt body.

## Speed Rules

- Use local workers, local models, and local GPU/VRAM lanes as tools to be sharpened, not as fragile exceptions.
- Prefer queued prompt-body batches over manual prompt surgery; this reduces idle gaps between worker finishes.
- Group adjacent variants by workflow and resolution so model/cache residency helps the next run.
- Keep unrelated chat/model lanes unloaded from the target GPU while the image lease is active, then record the restore decision.
- Use bounded low-load probes for queue/lease checks; do not use backend-only probes as acceptance for output quality.
- Treat queue priority and worker lease selection as quality controls too: the faster worker is not the right worker if it advances a future project past an unaccepted active project or breaks source-locked continuity.

## Required Receipt

Every material generation pass must leave a receipt with:

```json
{
  "skill": "media-krea2-worker-lease",
  "worker": "8003|8004|8005",
  "lease_status": "ready|blocked_active_worker|blocked_project_priority|blocked_vram|blocked_route",
  "prompt_body": "sanitized prompt-body id or path",
  "workflow_api": "sanitized workflow id or path",
  "queue_before": {},
  "queue_after": {},
  "outputs_copied": [],
  "non_actions": ["source_outputs_preserved", "queue_preserved", "foreground_preserved"],
  "next_prompt_body": "sanitized id or null"
}
```

## Guardrails

- Protect active queues and foreground apps; use hidden/guarded helpers if Windows execution is unavoidable.
- Do not clear, cancel, or restart a Comfy/Krea2 queue just to make a worker available.
- Do not let a future-project submit outrank an active project that still lacks operator acceptance.
- Do not promote an output because a worker completed. Route it through output-anchor QC and operator-visible acceptance gates.
- Do not upload prompts, references, private media, generated outputs, or hashes to public or remote services unless Eddie explicitly scopes that lane.
- Treat missing optional telemetry as degraded evidence and continue with a safer local probe; block only concrete unsafe-action exceptions, active-worker conflicts, or budget breaches.

## Companion Skills

- `$media-output-anchor-qc`
- `$media-comfy-desktop-recovery`
- `$media-workbench-worker-contracts`
- `$penny-reference-locked-imagegen`
- `$local-compute-usage`
