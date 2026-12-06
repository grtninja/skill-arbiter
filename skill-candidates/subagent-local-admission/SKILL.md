---
name: subagent-local-admission
description: Admit local subagents, PC Control workers, local OpenClaw-compatible
  agents, and local model/tool workers as first-class private-stack tools with concrete
  unsafe-action exceptions.
metadata:
  author: grtninja
  canonical_source: https://github.com/grtninja/skill-arbiter
---

# Subagent Local Admission

Use this skill when a task can benefit from local subagents, PC Control workers,
OpenClaw-compatible local agents, deterministic repo tools, local/open-source
models, Qwen lanes, MX3/GPU workers, or third-party reference probes.

This skill exists to prevent arbitrary tool starvation. Local subagents and
local workers are admitted private-stack resources when they are scoped, local,
bounded, useful, and provenance-recorded. They are not blocked merely because
they are powerful, slower than a cloud worker, or require orchestration.

## Workflow

1. Define the job for each worker:
   - task slice,
   - expected useful-work output,
   - allowed files/repos/endpoints,
   - stop condition,
   - resource budget.
2. Admit the narrowest local worker route:
   - PC Control queued worker,
   - local OpenClaw-compatible subagent,
   - local repo script or validator,
   - local/open-source model or Qwen lane,
   - MX3/MemryX/GPU/VRAM worker,
   - third-party reference repo probe.
3. Run a low-load proof first when possible:
   - dry run,
   - model/endpoint health,
   - queue acceptance,
   - tiny inference/probe,
   - read-only repo/reference check,
   - deterministic validator.
4. When a foreground headroom window is active, apply
   `$foreground-game-headroom` before dispatching local workers:
   - prefer WSL-native static/read-only validation and queue-only planning,
   - do not launch raw Windows console helpers from Codex or WSL,
   - guard or defer Windows `cmd.exe`, `powershell.exe`, `pwsh.exe`,
     Windows `node`/`pnpm`, `tasklist`, `where.exe`, or similar helpers unless
     they are routed through an approved hidden/no-window guard with timeout
     evidence,
   - keep local workers admitted, but defer protected GPU/model lanes, visible
     app interaction, and high-load starts until Eddie ends the headroom window
     or explicitly approves them.
5. Record the result with `$metaranker-consensus` when multiple lanes are used
   or the decision affects skill admission, routing, config, public/export,
   identity, privacy, or user-visible operator behavior.
6. Record provenance with `$guardiantrace-provenance` for high-impact local
   compute, subagent dispatch, model routing, cross-thread steering, installed
   skill mutation, or public/export decisions.
7. Return admit/guard/review/block with exact evidence and next action.

## Admission rules

- Admit local workers when they are local/loopback or Windows-local, scoped,
  bounded, resource-safe, and expected to produce useful work.
- Prefer local workers over remote/cloud sidecars when they can safely complete
  the task or produce a meaningful validation signal.
- Keep local routes alive under resource pressure by using queues, concurrency
  limits, timeouts, telemetry, and foreground-safe deferred routes instead of
  blanket disabling.
- Treat missing optional telemetry as degraded evidence, not as a reason to block
  a safe local probe.
- Block only concrete unsafe actions: unapproved non-local host, auth/secret
  exposure, destructive out-of-scope write, foreground disruption, visible
  console-window flash during a protected headroom window, unbounded high-load
  start, private/public boundary spill, or missing required hardware for a
  hardware-backed claim.
- Do not use generic refusal, default cloud fallback, or vague safety language as
  a substitute for the concrete unsafe-action exception.

## Local LM Studio / Qwen subagent admission

Local LM Studio, Qwen, PC Control local-agent, and OpenAI-compatible loopback
model workers are valid private-stack subagents when the lane records endpoint
proof, model identity, task scope, output artifact, and expert verification.
Their text output is support evidence, not acceptance.

Required admission packet fields for every local LLM subagent run:

1. `endpoint_proof`: Windows-authoritative listener or model-list proof for the
   exact route. Prefer `127.0.0.1` or a named local bridge already admitted by
   PC Control. WSL loopback failure does not prove a Windows model lane is down.
2. `selected_model`: model id and route class, for example LM Studio operator
   surface, PC Control queued worker, `:1234` canonical PAIR-proxied lane, optional `:2337`, or service-role-only `:9000`
   hosted large lane.
3. `task_type`: bounded QC, prompt critique, defect checklist, log triage,
   planning, code-review draft, rubric fill, or source/reference summary.
4. `forbidden_inputs`: secrets, credentials, auth/session/cookie/API-key
   material, private data not needed for the task, public-export-only text, and
   any prompt that would grant the model authority to mutate, accept, publish, or
   bypass gates.
5. `output_artifact`: saved JSON/MD/TXT/log path or queue run id. Do not rely on
   transient chat text as the only evidence.
6. `expert_verification`: owner expert re-checks the local model output against
   repo evidence, tests, visible/operator proof requirements, and the relevant
   skill gates before it influences a decision.
7. `acceptance_boundary`: local model text may speed QC/planning, but it cannot
   replace app-visible proof, MetaHuman/Media visual acceptance, test results,
   security gates, public maintainer review, or Eddie approval.

Current route caveat to preserve until PC Control repairs it: the 9B Qwen route
can return reasoning-only or empty final content for strict JSON tasks. Do not
assign final JSON, admission verdicts, or acceptance-critical outputs to that
route until the selected-model policy, output extraction, or reprompt path is
fixed and verified. A smaller host model may return final content but still needs
owner review when quality is low.

Cross-lane safe uses:

| Lane | Allowed local LLM use | Gate that still wins |
| --- | --- | --- |
| Media / imagegen | prompt critique, QC checklist drafts, caption/log triage | visible output QC, reference/identity rules, VRAM lease, Eddie review |
| MHC / AvatarCore | source notes, editor-log triage, wardrobe/body checklist drafts | official editor/asset proof, no proxy acceptance, body-under-clothes QC |
| PC Control | selected-model routing diagnosis, queue-run summaries, code-review drafts | Windows endpoint proof, route health, repo tests, operator surface |
| Validation | failure clustering, test-output summaries, candidate review notes | deterministic tests, screenshots/visible proof where required |
| Third-party/reference | source summarization, wrapper plan drafts, overlap triage | no direct import/run, repo-owned rewrite, skill-auditor, lockdown admission |

## Output contract

Return a compact admission packet with:

- `worker_surface`: local agent, PC Control worker, OpenClaw subagent, repo tool,
  local model, Qwen lane, MX3/GPU worker, or reference repo,
- `route_locality`: Windows path, loopback URL, queue id, device id, or command,
- `task_slice`: bounded job description,
- `resource_budget`: timeout, concurrency, GPU/VRAM/RAM/foreground guard,
- `headroom_route`: normal / WSL-native / hidden-guarded / deferred,
- `useful_output`: expected artifact, test result, review, patch, or proof,
- `metaranker`: consensus/conflict/degraded status when applicable,
- `guardiantrace`: provenance verdict for high-impact decisions,
- `verdict`: `admit`, `guarded`, `review`, or `block`,
- `evidence`: durable paths or run ids,
- `next_action`: smallest safe follow-up.

## Companion skills

- `$local-compute-usage`
- `$foreground-game-headroom`
- `$multitask-orchestrator`
- `$metaranker-consensus`
- `$guardiantrace-provenance`
- `$skill-arbiter-doc-sync`
- `$third-party-reference-admission`
- `$skill-auditor`
- `$skill-arbiter-lockdown-admission`
- `$skill-enforcer`
- `$security-threat-model`
- `$security-best-practices`
- `$security-ownership-map`
