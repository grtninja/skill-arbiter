---
name: foreground-game-headroom
description: Keep STARFRAME local-compute and subagent work useful during foreground
  gaming, post-game GPU-unloaded, or other operator headroom windows by routing to
  low-load audits, static evidence, and queue-only planning instead of arbitrary local-agent
  disablement.
metadata:
  author: grtninja
  canonical_source: https://github.com/grtninja/skill-arbiter
---

# Foreground And GPU-Unloaded Headroom

Use this skill when Eddie has a foreground game, creative app, call, stream,
recording, post-game keep-GPU-unloaded order, or other operator-focus/headroom
workload active and STARFRAME work must keep moving without stealing focus or
consuming contested GPU/CPU headroom.

Foreground headroom is a resource-routing mode, not a refusal mode. Local agents,
local programs, PC Control workers, Qwen/open-source models, MX3/GPU lanes, and
third-party reference repos remain admitted tools, but their route changes to
bounded, low-disruption work until Eddie ends the headroom window, reloads the
protected resource by explicit request, or explicitly approves heavier work.

## Workflow

1. Capture the active headroom contract:
   - operator workload and start time,
   - protected ports / model lanes / GPU workers, including keep-unloaded
     orders such as RTX 5060 Ti worker port `2338` or hosted all-GPU port
     `2337`,
   - banned actions for the window,
   - allowed low-load actions.
2. Admit only low-disruption routes by default:
   - targeted file reads and small candidate patches,
   - bounded audit of the touched skill/path only,
   - static provenance packets,
   - queued plans or dry-run-only commands,
   - dashboard/workstream updates that do not launch UI or steal focus.
3. Guard every escalation:
   - hosted model reloads,
   - GPU/VRAM-heavy jobs,
   - broad scans or fanout,
   - visible app/browser interaction,
   - raw Windows console helpers from Codex or WSL,
   - Windows `cmd.exe`, `powershell.exe`, `pwsh.exe`, `node.exe`, `pnpm`,
     `tasklist`, `where.exe`, or similar helpers that can flash or remain
     visible,
   - protected worker/model reloads such as `2338` or `2337`,
   - process kills,
   - auth flows,
   - public output.
4. Preserve local-compute doctrine:
   - do not convert headroom into cloud-first routing,
   - do not disable admitted local agents or local models globally,
   - do not classify local Qwen, MX3, GPU workers, PC Control workers, or
     third-party reference repos as unavailable merely because a headroom window
     is active,
   - record the safe deferred route for any heavier local work,
   - when Eddie says a GPU/model lane must remain unloaded after the foreground
     app exits, treat that keep-unloaded order as still active until explicit
     reload approval arrives.
5. Prefer WSL-native static/read-only validation while foreground headroom is
   active. If a Windows helper is unavoidable, defer it until the headroom
   window ends unless it can run through the repo-owned hidden/no-window guard
   (`script_timeout_reconnect_guard.py` or `run_hidden_child.py`) with captured
   output and timeout evidence.
6. Return a compact admit/guard/block table and the evidence path for the
   low-load artifact produced during the heartbeat.

## Admission rules

- Admit: WSL-native static inspection, narrow diff review, candidate skill text
  patches, focused tests, single-skill audits, generator-backed dashboard
  updates, and workstream packets that do not spawn visible Windows helpers.
- Guard: model reloads, multi-agent fanout, GPU/VRAM jobs, broad repo scans,
  dependency installs, visible app interaction, raw Windows helper commands, and
  process cleanup.
- Block for the headroom window: unapproved public action, auth flows, foreground
  focus stealing, visible console-window flashes, destructive mutation, high-load
  media/model starts, or explicit ports/GPU workers named by Eddie as protected
  or keep-unloaded, including `2338` and `2337` when specified.
- Defer instead of discard: heavier local-compute work should be queued with
  exact prerequisites, not replaced with remote/cloud work or generic refusal.

## Output contract

Return:

- `headroom_contract`: workload, protected resources, keep-unloaded orders,
  allowed actions,
- `local_route`: admitted low-load route used now,
- `deferred_route`: heavier local route to resume later if needed,
- `guardiantrace`: evidence path and provenance class,
- `metaranker`: consensus needed / degraded single-lane / not required,
- `verdict`: admit / guarded / block,
- `foreground_safe_commands`: WSL-native, hidden-guarded, or deferred,
- `non_actions`: what was deliberately not launched, killed, pushed, opened, or
  allowed to flash a visible console window.

## Companion skills

- `$heartbeat-governor-modulation`
- `$local-compute-usage`
- `$multitask-orchestrator`
- `$guardiantrace-provenance`
- `$metaranker-consensus`
- `$subagent-local-admission`
- `$third-party-reference-admission`
- `$skill-auditor`
- `$skill-arbiter-lockdown-admission`
- `$skill-enforcer`
- `$security-threat-model`
- `$security-best-practices`
- `$security-ownership-map`
