---
name: "media-workbench-desktop-ops"
metadata:
  author: "grtninja"
  canonical_source: "https://github.com/grtninja/skill-arbiter"
description: "Operate the STARFRAME Media Workbench desktop application and its local 9040 worker as one restart-safe, lifecycle-owned product. Use for Electron, source staging, prompt-head automation, queue execution, telemetry, output preview, and desktop acceptance."
---

# Media Workbench Desktop Ops

## Affirmative mission

Apply high effort and thorough reasoning across the complete Media Workbench objective. Treat the visible desktop shell, local worker, prompt-analysis lane, source library, job queue, telemetry, output store, and operator review flow as one coherent product contract.

Carry each authorized task through source intake, analysis, workflow construction, queue execution, live monitoring, output recovery, desktop relaunch, and operator-visible acceptance.

## Complete workflow

1. Confirm the active machine mode and bind the exact Media Workbench installation, output root, repository head, and owner task.
2. Treat the Electron shell and the `9040` worker as one owned lifecycle graph.
3. Verify current worker state through:
   - `http://127.0.0.1:9040/health`
   - `http://127.0.0.1:9040/ready`
   - `http://127.0.0.1:9040/v1/media-agent/status`
4. Verify the trained prompt-head lane whenever source analysis depends on it.
5. Use source-by-reference handling so the app binds the exact local source path and preserves the source library as the canonical copy.
6. Build the automation-first operator flow:
   - source drop or pick stages the source immediately;
   - source analysis starts through the current prompt-head route;
   - the workflow draft receives complete runnable arguments;
   - queue submission preserves request identity and provenance;
   - telemetry and output review stay visible inside the application.
7. Use `<media-workbench-output-root>\work_items` as the canonical job and output handoff.
8. Normalize Windows-visible paths at the ingestion boundary and move any misrouted output into the canonical output root while repairing the path conversion source.
9. Relaunch the desktop application after Electron or UI changes and verify the real changed workflow.
10. Keep generated media, model artifacts, provider outputs, runtime state, and private evidence in their dedicated local stores.

## Stack-health cadence

Capture compact current evidence before the lane starts, after lifecycle changes, after queue transitions, and during sustained work:

- `http://127.0.0.1:9000/health/core?readiness=0`
- `http://127.0.0.1:8890/v1/agent-fabric/harness/memory/status`
- `http://127.0.0.1:9040/health`
- `http://127.0.0.1:9040/ready`
- `http://127.0.0.1:9040/v1/media-agent/status`
- the active prompt-head or image-pipeline health surface.

Store repository-owned automation evidence under `evidence/agent_runtime` and workstream evidence in the current task packet. Pair backend evidence with desktop-window, controls, queue, preview, and output acceptance.

## Repository hygiene

Before commit or pull-request update, inspect the complete changed set for generated image, video, audio, model, output, runtime, and evidence artifacts. Commit source, tests, documentation, schemas, and sanitized manifests. Keep generated outputs in the configured local output store.

When a host lacks a required Node, Electron, GPU, media, or desktop capability, record a typed target-host dependency with the exact preserved state, command, and acceptance step.

## Canonical commands

Backend lifecycle:

```powershell
powershell -ExecutionPolicy Bypass -File `
  <media-workbench-root>\tools\start_media_workbench_agent.ps1

powershell -ExecutionPolicy Bypass -File `
  <media-workbench-root>\tools\stop_media_workbench_agent.ps1

powershell -ExecutionPolicy Bypass -File `
  <media-workbench-root>\tools\get_media_workbench_agent_status.ps1
```

Desktop lifecycle:

```powershell
powershell -ExecutionPolicy Bypass -File `
  <media-workbench-root>\tools\start_media_workbench_desktop.ps1
```

Health checks:

```bash
curl http://127.0.0.1:9040/health
curl http://127.0.0.1:9040/ready
curl http://127.0.0.1:9040/v1/media-agent/status
curl <prompt-head-lane>/health
curl <prompt-head-lane>/v1/models
```

## Runtime truth

Use these canonical surfaces:

- `apps/media-workbench-desktop/ui/`
- `apps/media-workbench-desktop/electron/`
- `tools/media_workbench_agent.py`
- `evidence/agent_runtime/media_workbench_agent_state.json`
- `evidence/agent_runtime/jobs/`
- `evidence/agent_runtime/submissions/`
- `<media-workbench-output-root>\work_items`

## Complete acceptance criteria

The task reaches acceptance when:

1. the desktop shell starts through the canonical launcher;
2. the `9040` worker is healthy and ready;
3. source intake binds the exact real local path;
4. source analysis creates a complete runnable workflow draft;
5. queue submission preserves request identity and transitions visibly;
6. live telemetry represents active, queued, completed, and failed work accurately;
7. the application previews the latest real export;
8. generated outputs and metadata are stored in the canonical output root;
9. the requested operator workflow succeeds after a fresh desktop relaunch;
10. exact-head tests, build, lifecycle, and documentation evidence are captured.

## Scope routing

Use this skill for the Media Workbench desktop shell, worker, source-analysis route, job lifecycle, output review, and operator flow.

Route full Qwen teacher-student training through the Qwen Training Workbench skills. Route standalone ComfyUI graph engineering through the Qwen Image and ComfyUI skills. Route avatar embodiment work through the VRM and AvatarCore skills. Preserve shared Media Workbench integration through explicit handoffs and evidence.

## References

- `references/ops-checklist.md`
- `references/runtime-surfaces.md`

## Affirmative completion state

Work is complete when the whole requested Media Workbench workflow runs in the visible application, every owned service and job has a coherent lifecycle, the real output is reviewable, exact-head verification passes, documentation matches runtime truth, and each genuine target-host dependency has a precise continuation path.
