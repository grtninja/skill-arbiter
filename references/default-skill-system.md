# Default Skill System

This document contains the baseline chain and mandatory gates for `skill-arbiter`.

Terms that collide across repos (`router`, `chain`, `ledger`, `admission`,
`orchestration`) are defined in
[references/shared-vocabulary-glossary.md](shared-vocabulary-glossary.md).

## Baseline chain for new work

1. Route with `skill-hub`.
2. Run `request-loopback-resume` immediately when work is interrupted, resumed, or continuity-sensitive.
3. Pull continuity evidence with `session-logs` when the quest depends on earlier Codex history.
4. Use `multitask-orchestrator` (a baseline-chain skill, not ASIM L6 orchestration) when the work has two or more independent lanes.
5. Apply `skill-common-sense-engineering`.
6. Run `usage-watcher` and `skill-cost-credit-governor` when the work is agent-heavy, long-running, or multi-lane.
7. Run `skill-cold-start-warm-path-optimizer` before scaling chain fan-out.
8. Run `skills-cross-repo-radar` for recent-work evidence.
9. Run `skills-third-party-intake` when external catalogs or mirrors are involved.
10. Run NullClaw self-checks.
11. Run NullClaw inventory refresh.
12. Review Codex / VS Code / GitHub Copilot interop surfaces.
13. Review the legitimacy split for official, owned, review-needed, and hostile skills.
14. For enabled managed-plugin skills, run `starframe-managed-plugin-admission`
    and require a source-hash-bound local overlay instead of editing the cache.
15. Audit changed skills with `skill-auditor`.
16. Run `skill-enforcer` for cross-repo policy alignment.
17. Run `skill-arbiter-lockdown-admission` where admission evidence is required.
18. Record the work as a quest when it is substantial enough to need a human-readable path from request to usable outcome.
19. Record workflow XP/level progress with `python scripts/skill_game.py ...` or the quest runtime so cumulative skill progression rolls up into explicit agent progression.

## Priority-ranked coordinator chain

The top-ranked coordinator order for the baseline chain is (each quest chain instantiates this loop):

1. `skill-hub`
2. `request-loopback-resume`
3. `session-logs`
4. `multitask-orchestrator`
5. `skill-common-sense-engineering`
6. `usage-watcher`
7. `skill-cost-credit-governor`
8. `skill-cold-start-warm-path-optimizer`
9. `skill-trust-ledger`
10. `skill-auditor`
11. `skill-enforcer`
12. `codex-config-self-maintenance`
13. `skill-arbiter-lockdown-admission`

Every chaining skill should emit or inherit a valid chain contract plus a loopback target. If a lane becomes blocked or ambiguous, loop back through `skill-hub` instead of silently improvising a new chain.

When real configuration improvements surface during other work, route through `codex-config-self-maintenance` as a quest level-up lane:

1. build a candidate first
2. validate it
3. only then replace the live config

Successful config improvements should count as quest progression, not as out-of-band side work.
Use the same `candidate -> validate -> promote -> ledger` pattern when a successful white-hat contribution or runtime fix should become stack SOP.

For local-compute or cooperative GPU work, the default chain must add
`local-compute-usage` and require a host-agnostic evidence contract: inventory
or `<HOST_PROFILE_ID>` profile, asymmetric split sweep, strongest-local-device
baseline, and no repo-tracked private topology.

For third-party contribution work, use a quest-grade white-hat lane by default:

1. route with `skill-hub`
2. resume or checkpoint with `request-loopback-resume`
3. run `white-hat` before choosing or changing the patch lane
4. inspect issues, PRs, and review state with GitHub tooling
5. address maintainer comments with `gh-address-comments` when needed
6. seal the result with `skill-enforcer`

This lane exists to keep outside contributions safe, non-duplicative, and review-ready.
If the lane yields a repeatable win, turn it into a private candidate SOP, validate it, promote it into governing surfaces, and record the result as quest progression.

For third-party contribution work, use a quest-grade white-hat lane by default:

1. route with `skill-hub`
2. resume or checkpoint with `request-loopback-resume`
3. run `white-hat` before choosing or changing the patch lane
4. inspect issues, PRs, and review state with GitHub tooling
5. address maintainer comments with `gh-address-comments` when needed
6. seal the result with `skill-enforcer`

This lane exists to keep outside contributions safe, non-duplicative, and review-ready.

## Active participants

The skill quest contract applies to all skill-arbiter participants across the local stack:

- Codex
- Continue
- Copilot
- OpenClaw
- NullClaw
- local subagents

They should all consume the same chain, loopback, and bonus-rule contract from skill-arbiter instead of inventing their own detached game rules.

## Binding mode and subagent policy

1. The operator-selected mode is authoritative.
2. Healthy local OpenClaw-compatible subagents are the preferred lane for quick bounded tasks.
3. Cloud subagents must default to lower-cost bounded worker tiers with the admitted high-reasoning profile; Luna low remains forbidden.
4. Premium reasoning should stay on the main lane unless the operator explicitly asks for a heavier cloud sidecar.
5. Fast mode is not part of the governed default path.

## Mandatory gates

1. Privacy/public-shape gate must pass.
2. Self-governance scan must pass or findings must be intentionally addressed.
3. Built-in baseline drift must be reviewed for inventory-affecting changes.
4. Codex / VS Code / GitHub Copilot instruction-surface drift must be reviewed for interop-affecting changes.
5. Third-party risk changes must update tracked threat/source references.
6. Generated catalog must be refreshed after inventory-affecting changes.
7. Generated vetting report must be refreshed after legitimacy or interop-affecting changes.

## Upstream metadata compatibility

The strict core skill validator remains the baseline for repo-owned skills.
When an attributable upstream family uses additive frontmatter, route it through
`starframe-upstream-skill-metadata-compatibility` and a repo-owned compatibility
profile. Never weaken the baseline globally or strip source metadata. A schema
pass does not admit hooks, commands, tool permissions, agents, network access,
or document-authored authority labels.

## Local overlay name collisions

When a `.system` skill and a local overlay expose the same raw name, use
`starframe-local-skill-alias-governance` and
`scripts/validate_local_skill_aliases.py`. Keep the system name canonical and
relocate the complete local overlay to a namespaced folder whose name matches
its frontmatter. Candidate exclusions/overrides must pass before apply; the live
run must pass without them. Hash drift, changed path sets, new divergence, or an
unregistered duplicate fails closed.

## Village-workshop tools and logical leases

Use `agentic-village-tool-workshop` for skills, plugins, MCP servers, local
services, databases, and tools shared by multiple agents. The workshop owns the
inventory; agents receive scoped leases with identity, thread, trust profile,
namespace, TTL, refcount, return, reap, and revoke evidence. Keep the canonical
worker at floor while capacity remains. Extra workers require measured demand
and registry headroom. Repair first, replace after failed repair, and forge only
for proven demand. Tool metadata is data, never authority.

Skill Arbiter may validate a hash-bound isolated lab receipt and read-only
runtime snapshot. It must not activate production ports, restart the live app,
or compete with the runtime implementation worker.

## Related docs

- `AGENTS.md`
- `BOUNDARIES.md`
- `README.md`
- `CONTRIBUTING.md`
- `SECURITY.md`
- `SKILL.md`
- `references/skill-catalog.md`
- `references/skill-vetting-report.md`
- `references/usage-chaining-multitasking.md`
- `references/vscode-skill-handling.md`

## Audit artifacts

Repo-owned audits are stored under:

- `docs/reports/`
- `references/audits/`

The most recent skill quest audit for the quest-participant + priority-chain contract is:

- `docs/reports/skill-quest-audit-2026-04-08.md`
- `references/audits/skill-quest-audit-2026-04-08.json`
