---
name: "imagegen-disconnect-recovery"
metadata:
  author: "grtninja"
  canonical_source: "https://github.com/grtninja/skill-arbiter"
description: "Recover interrupted still-image generation lanes after reconnects, extension restarts, missing-frame gaps, or ambiguous promotion snapshots without restarting valid batches or losing provenance."
---

# Imagegen Disconnect Recovery

Use this skill when a still-image generation lane reconnects, disconnects,
times out at the chat surface, resumes after compaction, loses visible progress,
or produces ambiguous promotion/recovery evidence.

This skill is recovery governance. It does not replace the engine skill. Pair it
with the engine skill actually used and with `$penny-reference-locked-imagegen`
for Penny work.

## Workflow

1. Preserve the active image turn, target folder, and operator surface before
   restarting or regenerating anything.
2. Build a recovery packet from bounded local evidence:
   - latest workstream artifact for the lane
   - batch or pipeline state file
   - target folder manifest and actual generated files
   - engine request/provenance metadata
   - live stack health for required local surfaces
3. Classify the interruption:
   - `disconnect_recovery`: stream, extension, chat, or surface reconnect while
     the generation request may still be valid
   - `timeout_recovery`: operator-explicit timeout or tool-enforced expiration
   - `credential_recovery`: auth scope, account, API-key, or provider access
     failure
   - `route_recovery`: wrong app lane, wrong project route, wrong output root, or
     missing local service
4. Inventory generated outputs in the Windows-visible target folder before any
   retry.
5. Resume only missing frames or assets. Do not restart a valid completed frame
   just because the chat surface lost context.
6. Use repo-owned Media Workbench tools for repeatable frame continuation.
   Target folders are output folders, not tool/script workspaces.
7. Write a deterministic recovery verdict before closing the lane.

## Required Recovery Verdict

Every recovery packet must record:

- `image_recovery_verdict`: `recovered`, `lost`, or `deferred`
- `lane_id` or parent workstream id
- `target_folder_windows`
- `target_folder_verified`
- `confirmed_outputs`
- `missing_outputs`
- `engine_provider`
- `engine_request_id` or `engine_request_evidence`
- `interruption_class`
- `next_action`
- `blocked_reason` when verdict is `deferred`

Zero-result promotion snapshots are not proof of failure by themselves. Record
`expected`, `attempted`, `actual`, and `evidence_reason` so a narrow snapshot
does not erase earlier generation evidence.

## Stack Health Cadence

Before recovery work and periodically during long imagegen lanes, verify the
required local surfaces with compact probes:

- `http://127.0.0.1:9000/health/core?readiness=0`
- `http://127.0.0.1:8890/v1/agent-fabric/harness/memory/status`
- `http://127.0.0.1:9040/health` when Media Workbench is involved
- `http://127.0.0.1:9040/ready` when queue or resume behavior is involved
- the active engine/provider health surface, when locally available

Record probe time, surface, status, and any blocker in the recovery packet. Do
not paste secrets, raw private media, or private prompt payloads into reports.

## Media Workbench Resume Contract

For missing-frame recovery, the batch state must identify the repo-owned runner:

`G:\GitHub\<PRIVATE_REPO_B>\tools\run_imagegen_frame_from_state.py`

The recovery state must prove:

- `disconnect_recovery.next_missing_frame` is set when resuming a frame
- resume is one-frame-only unless Eddie explicitly approves a larger retry
- batch restart is not allowed by default
- generation wait is unbounded unless Eddie explicitly sets an override
- manifests and logs land in the Windows-visible target folder
- no `.py`, `.ps1`, `.sh`, `.cmd`, `.bat`, `.js`, `.mjs`, `.cjs`, or `.vbs`
  runner is created inside the target folder

## Review Discipline

For repo or skill changes produced by this recovery lane:

1. Run the relevant local validation first.
2. Run `skill-auditor` and `skill-arbiter-lockdown-admission` for skill edits.
3. Request Codex code review only on the current head, and only once per
   unchanged head SHA.
4. Treat a clean review as supporting evidence, not as a substitute for local
   runtime proof.

## Loopback

If recovery remains unresolved:

1. Write the recovery verdict as `deferred`.
2. Capture the exact blocker and next action.
3. Preserve the target folder and state paths.
4. Route back through `$request-loopback-resume` before attempting generation
   again.
