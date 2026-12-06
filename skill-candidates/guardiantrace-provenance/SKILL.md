---
name: guardiantrace-provenance
description: Build GuardianTrace provenance packets for high-impact local-compute,
  headroom/keep-unloaded, identity, privacy, model-routing, skill-admission, cross-thread
  steering, or public/export decisions before they become standing doctrine.
metadata:
  author: grtninja
  canonical_source: https://github.com/grtninja/skill-arbiter
---

# GuardianTrace Provenance

Use this skill when a decision can change local-compute admission, model-routing,
subagent dispatch, cross-thread steering, identity/persona continuity, privacy
boundaries, public/export posture, or repo/config governance.

GuardianTrace is the provenance firewall. It does not block admitted local tools
by default. It records why a local agent, program, model, MX3/GPU worker, PC
Control worker, Qwen/Comfy lane, or reference repo is admitted, guarded, reviewed,
or blocked.

## Workflow

1. Capture the authority chain:
   - Eddie's exact directive and timestamp,
   - governing repo/config/skill/AGENTS/MEMORY source,
   - current local evidence path or command,
   - whether the evidence is `confirmed`, `supporting`, `degraded`, `conflicted`, or `stale`.
2. Define the boundary:
   - private/local-only, public/export, auth/secret, destructive-write,
     foreground/resource, foreground-safe command, keep-unloaded GPU/model lane,
     or high-load boundary,
   - Windows path, loopback URL, device id, queue id, repo command, protected
     port, or deferred route proving route locality.
3. Record the admitted tool surface:
   - local agent, local program, local/open-source model, MX3/MemryX, GPU/VRAM, PC Control, Qwen/Comfy, reference repo, or deterministic validator.
4. Attach MetaRanker evidence when the decision is high-impact:
   - lane owner,
   - adjacent affected lanes,
   - consensus/conflict notes,
   - degraded single-agent basis if fanout is unavailable,
   - staged/deferred lane records when `$foreground-game-headroom` or
     `$local-compute-usage` keeps protected local resources unloaded.
5. Emit the verdict:
   - `admit`: safe local tool use inside scope,
   - `guarded`: concrete unsafe-action or route-specific guard while preserving a safe local route,
   - `review`: non-blocking clarity gap,
   - `block`: exact unsafe action or missing GuardianTrace/MetaRanker proof.
6. Store a durable packet under `$CODEX_HOME\workstreams` or the repo-owned evidence folder and reference only public-safe paths in public/export contexts.

## Headroom / Keep-Unloaded Provenance

When Eddie declares foreground-safe command mode or a post-game keep-unloaded
order, GuardianTrace must preserve the exact route constraint instead of letting
it decay into generic refusal or cloud fallback. Capture:

- the directive timestamp and wording,
- whether the foreground app is active or already closed,
- protected lanes such as RTX 5060 Ti worker port `2338` or hosted all-GPU port
  `2337`,
- raw Windows console helper restrictions (`cmd.exe`, `powershell.exe`,
  `pwsh.exe`, Windows `node`/`pnpm`, `tasklist`, `where.exe`, or similar),
- admitted low-disruption route such as WSL-native static/read-only validation,
  candidate patch, single-skill audit, workstream packet, or generator-backed
  dashboard update,
- deferred local route and explicit reload approval required,
- non-actions proving no raw Windows helper, protected port reload, high-load
  model/media start, process kill, public/auth action, or focus stealing occurred.

A keep-unloaded packet can still return `admit` for local compute when the
current action uses the safe route. Return `guarded` or `block` only for the
protected reload, visible console helper, or other concrete unsafe action.

## Required packet fields

- `directive`: exact instruction and timestamp.
- `authority_sources`: local docs, skills, memory, repo files, or command outputs used.
- `tool_surface`: admitted or evaluated local tool.
- `route_locality`: Windows path, loopback endpoint, queue/device id, or repo command.
- `privacy_boundary`: private/local, public-safe, auth/secret, adult/private enclave, or client boundary.
- `resource_boundary`: foreground/focus, foreground-safe command, GPU/VRAM, keep-unloaded lane, RAM/CPU, high-load, or no-high-load.
- `protected_resources`: ports, workers, model lanes, devices, or commands that must remain deferred, such as `2338` or `2337`.
- `non_actions`: forbidden actions not taken during the packet window.
- `metaranker`: consensus/conflict/degraded-basis summary for high-impact decisions.
- `verdict`: `admit`, `guarded`, `review`, or `block`.
- `evidence`: artifact paths, hashes, run ids, logs, tests, or endpoint proof.
- `next_action`: deterministic follow-up or rollback path.

## Guardrails

- Do not use GuardianTrace as a vague refusal label. A `block` verdict must name the concrete unsafe action or missing high-impact provenance gate.
- Remote/cloud fallback is not justified solely because a local tool is powerful or slower; preserve the admitted local route unless a concrete unsafe-action exception is recorded.
- Do not copy private source bytes, secrets, raw private prompts, adult/private reference material, or client data into public/export packets.
- If evidence is stale or conflicted, mark it and continue with the safest reversible local probe instead of pretending certainty.
- If the decision mutates live config, installed skills, standing heartbeats, or repo governance, preserve a backup/diff and update the restore note.
- Do not treat a keep-unloaded GPU/model order as evidence that local tools are unavailable; record it as a protected-resource constraint and route to safe local work.

## Companion skills

- `$foreground-game-headroom`
- `$metaranker-consensus`
- `$local-compute-usage`
- `$multitask-orchestrator`
- `$third-party-reference-admission`
- `$subagent-local-admission`
- `$skill-auditor`
- `$skill-arbiter-lockdown-admission`
- `$skill-arbiter-doc-sync`
- `$skill-enforcer`
- `$security-threat-model`
- `$security-best-practices`
- `$security-ownership-map`

## Output contract

Return a concise GuardianTrace packet with:

1. decision scope,
2. authority/evidence sources,
3. admitted local tool route,
4. MetaRanker consensus/degraded basis,
5. admit/guard/review/block verdict,
6. exact artifact path and next action.
