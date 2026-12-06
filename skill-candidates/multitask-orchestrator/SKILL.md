---
name: multitask-orchestrator
description: Split multi-lane requests into deterministic workstreams and merge them
  with explicit evidence checks, including headroom-aware staged/deferred MetaRanker
  routes when heavy fanout or protected GPU/model lanes are unavailable.
metadata:
  author: grtninja
  canonical_source: https://github.com/grtninja/skill-arbiter
---

# Multitask Orchestrator

Use this skill when one request contains multiple independent lanes that should run in parallel.

## MetaRanker Operational Doctrine

Treat MetaRanker as an operating doctrine for fanout work, not a single worker. Codex is the orchestrator: it frames the question, admits tools, dispatches subagents/local agents/local models/reference-repo probes when fanout is appropriate, compares their evidence, and makes the final recommendation only after consensus and GuardianTrace provenance are recorded.

- Use multiple independent scan/probe/compare/validate lanes for high-impact, ambiguous, cross-repo, policy-sensitive, runtime, config, security, model-routing, or user-visible acceptance decisions.
- Admit local agents, local programs, reference repositories, deterministic scripts, validators, and local models as governed tools when they are relevant to the lane and allowed by the active task scope.
- Healthy local OpenClaw-compatible subagents are preferred before cloud sidecars; cloud/remote sidecars are lower-priority, lower-cost bounded worker lanes with the admitted high-reasoning profile unless Eddie explicitly chooses another route.
- Require consensus evidence before high-impact decisions: record where lanes agree, where they conflict, what evidence class each lane produced, and which lane is authoritative for the final decision.
- Require GuardianTrace evidence for decisions that can affect identity, privacy, runtime routing, public trust, repo integrity, config/memory governance, or user-visible operator surfaces.
- Do not let an arbitrary lone-agent judgment decide a fanout-appropriate lane unless scope, risk, or tool availability makes fanout impossible; in that case, record the degraded single-agent basis explicitly.

## Headroom-Aware MetaRanker

MetaRanker remains active during foreground-safe or keep-unloaded windows, but
its execution route changes. Headroom is not permission to disable local agents,
local models, PC Control workers, MX3/GPU workers, or reference repos; it is a
reason to stage, defer, or use low-disruption evidence until the protected route
is explicitly available.

When `$foreground-game-headroom` or `$local-compute-usage` reports a protected
headroom contract:

1. Prefer WSL-native static/read-only lanes, candidate patches, single-skill
   audits, and existing artifact comparison.
2. Convert heavy fanout into a staged MetaRanker packet: record intended lanes,
   why they are deferred, what artifact each lane must produce later, and which
   lane can safely run now.
3. Keep local subagents and local model routes admitted, but queue/defer protected
   execution such as RTX 5060 Ti worker port `2338` or hosted all-GPU port
   `2337` until Eddie explicitly asks to reload them.
4. Do not launch raw Windows console helpers from Codex or WSL. If a Windows
   helper is unavoidable, use a hidden/no-window guard with captured timeout
   evidence or defer.
5. Mark any single-lane result during headroom as `degraded_basis`, not
   full consensus, unless all required low-load lanes actually ran and agreed.
6. Preserve GuardianTrace provenance for what was admitted, what was deferred,
   and what would be unsafe under the active headroom contract.

## Trigger Conditions

Use `multitask-orchestrator` when all are true:

1. At least two lanes can proceed without blocking each other.
2. Each lane has a clear success artifact or pass/fail signal.
3. The final response must merge outcomes from all lanes.

Do not use this skill for single-lane work or tightly coupled sequential changes.

## Workflow

1. Define lanes with stable IDs (`lane-a`, `lane-b`, ...), owners, and expected outputs.
2. Assign each lane a minimal chain (`skill-hub` routed) and explicit guardrails.
3. Admit governed tools for each lane: subagents, local agents, local models, scripts, reference repos, validators, and read-only probes as allowed by the active task.
4. Run lanes in parallel when safe; otherwise run them in deterministic staged order with the same evidence requirements. During headroom, use WSL-native/static lanes now and record heavier local-agent/model/GPU lanes as deferred rather than disabled.
5. Capture per-lane evidence (artifacts, checks, unresolved risks, GuardianTrace/provenance notes).
6. Compare lane outputs for agreement, conflict, evidence class, and authority before deciding.
7. Merge lanes only after all required gates pass and consensus is recorded for high-impact decisions.
8. If any lane blocks, route that lane through `request-loopback-resume` and continue non-blocked lanes.

## Lane Contract

Each lane must provide:

- `objective`: one sentence scope
- `inputs`: files/repos/skills used
- `checks`: commands or validation gates
- `artifacts`: JSON/log/doc paths
- `status`: `pass`, `fail`, `blocked`, or `deferred`
- `next_action`: deterministic follow-up
- `metaranker_role`: `scan`, `probe`, `compare`, `validate`, `adjudicate`, or `support`
- `guardiantrace`: provenance, boundary, privacy, identity, and authority evidence when relevant
- `consensus`: agreements, conflicts, confidence/evidence class, and degraded-basis note for headroom-staged lanes

## Merge Rules

1. Merge only `pass` lanes.
2. `blocked` lanes require loopback state before completion.
3. `fail` lanes must include root cause and remediation lane.
4. High-impact decisions require recorded consensus and GuardianTrace evidence before final recommendation.
5. If fanout was appropriate but unavailable, state the degraded basis and do not present the result as consensus-backed.
6. Final response includes:
   - lane summary table
   - unresolved risks
   - exact artifact references

## Guardrails

- Keep lane scope minimal; avoid cross-lane file overlap when possible.
- Prefer deterministic scripts/evidence over free-form narrative.
- Do not suppress failing lane results to unblock completion.
- Do not substitute a lone-agent decision for MetaRanker fanout on high-impact work unless the degradation is explicit and justified.
- Keep admitted tools inside the active task scope; do not launch high-load services, protected GPU/model lanes, raw Windows console helpers, or live config mutation unless the user explicitly authorized that lane.
- Preserve keep-unloaded orders for `2338`, `2337`, or other named worker/model lanes until Eddie explicitly approves reload.

## Companion skills

- `$foreground-game-headroom`
- `$local-compute-usage`
- `$subagent-local-admission`
- `$metaranker-consensus`
- `$guardiantrace-provenance`

## References

- `references/lane-contract.md`

- `$skill-arbiter-doc-sync`

- `$subagent-local-admission`
