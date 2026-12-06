---
name: "media-workbench-worker-contracts"
metadata:
  author: "grtninja"
  canonical_source: "https://github.com/grtninja/skill-arbiter"
description: "Guard the STARFRAME Media Workbench worker ownership contract, queue/work-item lifecycle, and desktop-to-worker status surfaces. Use when changes touch `9040`, job payloads, resumable work items, operator snapshots, or worker-facing docs/tests."
---

# Media Workbench Worker Contracts

Use this skill when the Media Workbench `9040` worker contract changes and the desktop shell, queue lifecycle, and operator-visible state all need to stay aligned.

## Workflow

1. Read the target repo `AGENTS.md` and the operator app contract first.
2. Treat the repo as the sole owner of the `9040` worker contract, local dashboard, and thin desktop shell.
3. Inspect these worker surfaces together:
   - `/health`
   - `/ready`
   - `/v1/media-agent/status`
   - `/v1/media-agent/jobs`
   - `/v1/media-agent/summary`
4. Preserve operator-visible workflow state:
   - `active_job_id`
   - queue depth and tracked jobs
   - resumable work item target
   - draft state continuity
   - output/artifact visibility
   - `resume_latest` or equivalent resume target semantics
   - blocking reason and phase status when a job cannot proceed
5. Validate desktop-to-worker coupling:
   - healthy worker reuse when already up
   - repo-owned bootstrap when down
   - queue, cancel, retry, and resume-latest routes stay consistent
   - runtime snapshot and operator snapshot still describe the same active systems
6. When job payloads or status fields change, update Electron IPC, docs, and tests in the same pass.
7. For imagegen and interrupted-work recovery, prove that status, jobs, and
   summary agree on the same active job, queue, output root, and resume target
   before declaring the worker contract healthy.
8. Validate Windows/WSL path normalization when workers handle Windows-visible
   media roots. Native Windows execution must preserve `C:\...` or `G:\...`
   paths; WSL-only execution may map them to `/mnt/<drive>/...`.
9. If malformed output paths create repo-local generated folders, preserve the
   artifacts under the configured Media output root, then fix the path contract.
   Do not commit the malformed generated folder.

## Required Evidence

- worker health and ready proof
- current status or summary payload
- queue or work-item lifecycle proof for the changed path
- status/jobs/summary consistency proof when resume behavior is in scope
- note of any operator-visible field that changed
- exact docs/tests updated with the contract change

## Guardrails

- Sister repos may submit work through the worker, but they do not redefine the contract.
- Do not hide or silently reset active job, draft, or resume state.
- Keep source-by-reference behavior intact; do not duplicate the source library to satisfy the UI.
- Do not stage generated images, videos, audio, model binaries, output folders,
  provider metadata, or runtime evidence as part of worker fixes.
- If worker health, queue lifecycle, or resume semantics are ambiguous, fail closed and report the contract as unresolved.

## Best-Fit Companion Skills

- `$media-workbench-desktop-ops`
- `$local-compute-usage`
- `$docs-alignment-lock`
- `$skill-common-sense-engineering`

## Scope Boundary

Use this skill only for the Media Workbench worker contract and its desktop/operator coupling.

Do not use it for:

1. generic Comfy workflow tuning without contract changes
2. full training-workbench tasks
3. VRM or avatar runtime work

## References

- `references/worker-contract-checklist.md`

## Loopback

If this lane is unresolved, blocked, or ambiguous:

1. capture the failing worker route or status field
2. route back through `$skill-hub` for chain recalculation
3. resume only after the updated chain returns a deterministic contract fix path

## 2026-05-05 autonomous image-pipeline update

- The Media/Image Pipeline must be operable by local AI without Codex babysitting: queue state, staged prompt packet, active draft, output recovery, and comparison verdict must be machine-readable and resumable.
- Native Codex imagegen may be preferred when Eddie is directly driving Codex, but the local Qwen/Comfy route must preserve enough prompt/provenance/output evidence to compare against native outputs later.
- If Eddie says not to interrupt his workspace, validate from worker APIs, logs, workstreams, and file artifacts only; do not foreground, reload, screenshot, or move app windows.
- Qwen image comparison runs should use a 30-minute image window and preserve candidate SHA/path/operator verdict. Do not reuse video-generation timeout assumptions.
