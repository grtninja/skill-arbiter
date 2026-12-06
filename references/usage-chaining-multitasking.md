# Skill Usage, Chaining, and Multitasking Guide

This guide defines the current safe chaining model for `skill-arbiter` as a live NullClaw host security app.

## Standard host-security chain

Use this sequence for non-trivial skill governance work:

1. `skill-hub`
2. `skill-common-sense-engineering`
3. `skills-cross-repo-radar`
4. `skills-third-party-intake` when external catalogs are involved
5. NullClaw self-checks
6. NullClaw inventory refresh
7. `starframe-managed-plugin-admission` when an enabled plugin skill participates
8. `starframe-local-skill-alias-governance` when `.system` and local raw names collide
9. `skill-auditor`
10. `skill-arbiter-lockdown-admission`
11. `skill-enforcer`
12. Record the result as a quest with checkpoints, deliverables, and evidence when the work produces a governed usable outcome

## OpenClaw / NullClaw cross-repo chain

Use this when recent work spans multiple repos and upstream agent-skill surfaces:

1. `skill-hub`
2. `skills-cross-repo-radar`
3. `skills-third-party-intake`
4. `skill-openclaw-nullclaw-integration`
5. `code-gap-sweeping`
6. NullClaw self-checks
7. NullClaw inventory refresh
8. `docs-alignment-lock`
9. `skill-auditor`
10. `skill-enforcer`

## Cybertron fabric host ops chain

Use this when building or auditing Cybertron host readiness, repo parity, model placement, or VRM display contracts:

1. `skill-hub`
2. `skills-cross-repo-radar`
3. `skill-common-sense-engineering`
4. `multitask-orchestrator`
5. `cybertron-fabric-host-ops`
6. `skill-auditor`
7. `skill-arbiter-lockdown-admission`
8. `skill-enforcer`

## Multitasking rule

Split independent lanes explicitly, then merge only after each lane returns evidence.

Common lanes:

1. runtime or API implementation
2. source discovery and risk review
3. docs and policy alignment
4. app bring-up / operator verification
5. quest closeout and evidence packaging

When the work includes cooperative GPU scheduling or local-compute throughput,
add `local-compute-usage` as a dedicated evidence lane. That lane must capture
inventory/profile input, asymmetric split sweeps, and strongest-device baseline
proof while keeping private workstation topology out of repo-tracked docs.

Use `multitask-orchestrator` when available. If not, apply the same split/merge discipline manually.

When lanes share skills, plugins, MCPs, local services, or databases, route them
through `agentic-village-tool-workshop`. Issue logical leases against one
canonical resource inventory; do not spawn one process per lane. A second
worker requires measured capacity pressure and registry headroom, not merely a
second agent. Return or revoke leases at lane closeout and preserve secret and
namespace isolation.

## Subagent routing policy

1. The user chooses the operating mode. Arbiter recommendations may inform the plan, but they must not silently switch the session away from the operator-selected mode.
2. Prefer healthy local OpenClaw-compatible agents for quick bounded subagent tasks.
3. Treat local and cloud subagents as one governed pool, but preserve premium model-tier budget by assigning cloud lanes to lower-cost bounded worker tiers first while keeping their admitted high-reasoning profile.
4. Use heavier cloud reasoning only when the operator explicitly asks for it or a hard blocker justifies it.
5. Fast mode is not part of the default governed subagent workflow.

## Evidence to keep

- privacy gate result
- self-governance result
- inventory refresh artifact
- supply-chain findings
- skill-auditor output
- managed-plugin overlay validation when plugin skills participate
- local alias registry validation when system/local skill names collide
- workshop registry, lease, duplicate-worker, and signed lab-receipt validation
  when shared tools participate
- recent-work radar artifact
- generated skill catalog refresh
- quest closeout artifact when the work was executed as a quest

## Guardrails

1. Do not disable built-ins to make overlays work.
2. Do not auto-install directly from unvetted third-party sources.
3. Do not run heavy inventory work as part of cold-start health polling.
4. Do not open an external browser as part of the app path.
5. Keep repo-tracked docs public-shape only.
