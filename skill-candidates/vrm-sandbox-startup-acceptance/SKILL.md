---
name: "vrm-sandbox-startup-acceptance"
metadata:
  author: "grtninja"
  canonical_source: "https://github.com/grtninja/skill-arbiter"
description: "Validate and repair VRM Sandbox startup acceptance with PAIR-proxied :1234 model front door, frontend/backend bring-up, package freshness, and avatar-runtime launch proof. Use when launch behavior, chat handoff, voice truth, model routing, or runtime bridge acceptance must be verified end to end."
---

# VRM Sandbox Startup Acceptance

Use this skill for VRM Sandbox startup, relaunch, and exact-package acceptance.

## Authority snapshot

Before acting, read the current repository settings and operator-approved routing contract. The default model authority is:

```text
http://127.0.0.1:1234/v1
```

`:2337` is optional only when the current repository/configuration explicitly selects it. `:9000` is never a language-model route or fallback; it is reserved for MX3/device/DFP/telemetry/RAG support roles when that service is actually configured.

If an installed copy of this skill, an old receipt, or a generated catalog conflicts with the current repository/configuration, classify `installed_skill_contract_drift`, follow the newer owner-approved repository/configuration, and repair/reinstall the skill rather than obeying the stale copy.

## Workflow

1. Read the current VRM Sandbox settings, launcher contract, and package-freshness policy.
2. Preflight the workspace, the selected `:1234/v1` model, and only the supporting services declared by the current profile.
3. Identify the canonical start/stop flow for the desktop shell and supporting services.
4. Preserve unrelated processes and resident owner state. Clear only stale repo-owned windows, listeners, and process generations proven to belong to this launch.
5. Build or select the exact committed package and record its source SHA and package hashes.
6. Launch through the canonical accepted path and verify:
   - frontend and required backend services are healthy together;
   - no empty `cmd.exe`, `powershell.exe`, or `pwsh.exe` windows appear;
   - the selected model request reaches `http://127.0.0.1:1234/v1` unless an explicit current override is recorded;
   - no stale `:9000` language-model fallback occurs;
   - package freshness, state restore, overlay behavior, and single-instance ownership remain correct.
7. Validate avatar runtime, chat/action routing, ASR, and voice truth after launch.
8. Mark the pass incomplete if any required source, package, process, model, or visible-runtime gate remains open.

## Required evidence

- startup command or launcher used;
- source branch and exact commit SHA;
- executable/app.asar or equivalent package hashes;
- selected model endpoint and live selected-model request result for `:1234/v1`;
- explicit status of optional `:2337` and service-role-only `:9000`, without probing absent services as mandatory dependencies;
- frontend window and single-instance proof;
- backend/runtime health proof;
- package-freshness result;
- visible avatar/chat/action behavior actually observed;
- exact chat, ASR, voice, overlay, or service failures that remain.

## Guardrails

- Treat `:1234` as the canonical PAIR-proxied model front door (LM Studio engines on `:1235+` are lifecycle/health only, never a client endpoint); `:2337` is optional and explicitly selected, and `:9000` is service-role-only.
- Require a live selected-model request on `:1234` for model-route acceptance.
- Do not claim launch success from backend health alone.
- Do not accept a startup path that flashes an empty shell window.
- Keep authentic Penny voice fail-closed when the required hash-bound voice package is absent.

## Best-fit companion skills

- `$desktop-startup-acceptance`
- `$repo-d-setup-diagnostics`
- `$repo-d-ui-guardrails`
- `$local-compute-usage`
- `$windows-process-lifecycle-hygiene`
- `$verification-before-completion`

## Scope boundary

Use this skill for VRM Sandbox startup and launch acceptance only. Route deeper avatar-material, animation, scene, or round-trip issues to the more specific VRM skills.
