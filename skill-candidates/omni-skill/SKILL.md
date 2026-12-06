---
name: "omni-skill"
metadata:
  author: "grtninja"
  canonical_source: "https://github.com/grtninja/skill-arbiter"
description: "Use when a task may require multiple skills, plugins, MCP servers, connectors, tools, or an unavailable capability; especially when the user should not have to name a skill manually, capability coverage is uncertain, or missing capability research and creation may be required."
---

# Omni Skill

## Overview

Omni is the capability intake router above `skill-hub`. It reviews the available capability surface, selects the smallest complete task-relevant stack, and delegates genuine capability gaps to a dedicated research sub-agent so the parent task can keep moving.

## Core flow

1. **Inventory** the available skills, plugins, MCP servers, connectors, tools, local services, repo-local instructions, and task-relevant installed capability metadata.
2. **Score** required task capabilities against that inventory.
3. Deep-load only the highest-confidence task-relevant candidates. Do not deep-load the entire catalog.
4. If coverage is sufficient, route the selected chain through `skill-hub` and use `skill-mcp-hierarchy` for tool/app/MCP selection.
5. If any required capability is materially uncovered, emit `OMNI_RESEARCH_REQUIRED` and spawn a dedicated research sub-agent with a self-contained gap capsule.
6. Reconcile the research result as `ADOPT`, `ADAPT`, `CREATE`, or `CAPABILITY_UNRESOLVED`.
7. **Create or adapt** a missing skill only when research proves that existing admitted capability is insufficient. Use `skill-creator-openclaw` for skill construction.
8. **Validate capability** through `skill-auditor` and `skill-arbiter-lockdown-admission`; preserve operator, privacy, licensing, provenance, and runtime boundaries.
9. Register the admitted capability in the current inventory/catalog surfaces.
10. **Retry original task** from the unresolved capability boundary rather than restarting completed work.

## Capability coverage

For each required capability, classify coverage as:

- `covered`: admitted capability directly satisfies the requirement.
- `composable`: two or more admitted capabilities jointly satisfy it without hidden manual work.
- `partial`: useful capability exists but a material requirement remains uncovered.
- `missing`: no adequate capability is currently available.
- `ambiguous`: discovery evidence conflicts or cannot prove availability.

`covered` and `composable` may proceed. `partial`, `missing`, and `ambiguous` require targeted research unless the uncovered portion is nonessential to the user's requested outcome.

## Research sub-agent

The dedicated research sub-agent receives only the missing capability, current task boundary, platform/runtime constraints, installed candidate summary, authority/privacy constraints, and relevant rows from `references/research-table.md`.

The research sub-agent is independent from implementation ownership. It does not take over the parent task, mutate unrelated work, publish externally, or silently install third-party capability. It returns the contract in `references/research-agent-contract.md`.

Use multiple research sub-agents only for genuinely independent missing capability domains. Reconcile their outputs before creating or adopting anything.

## Research and creation rules

- Prefer admitted installed capability over external discovery.
- Prefer authoritative sources and maintained first-party implementations.
- Research the missing domain, not the entire internet.
- Stop research when the stopping rule in `references/research-table.md` is satisfied.
- If a suitable existing capability is found, prefer `ADOPT` or `ADAPT` over creation.
- If creation is required, produce the smallest reusable capability that closes the proven gap.
- A newly created or adapted skill is not available to the parent task until validation and admission succeed.
- If evidence remains insufficient, return `CAPABILITY_UNRESOLVED` with the exact missing evidence and safe continuation path.

## Output contract

Before execution, Omni records:

- `task`
- `required_capabilities[]`
- `inventory_sources[]`
- `coverage_by_capability`
- `selected_stack[]`
- `deep_loaded[]`
- `intentionally_skipped[]`
- `research_gaps[]`
- `research_agents[]`
- `adopt_adapt_create_results[]`
- `validation_results[]`
- `retry_boundary`
- `completion_criteria[]`

## Integration

- `skill-hub`: complete task-relevant chain assembly and lane reconciliation.
- `skill-mcp-hierarchy`: least-privileged app/MCP/tool routing after capability selection.
- `multitask-orchestrator`: independent implementation lanes.
- `skill-creator-openclaw`: missing-skill creation after research.
- `skill-auditor`: skill/capability validation.
- `skill-arbiter-lockdown-admission`: final admission before use.
- `agentic-village-tool-workshop`: shared persistent tool/service ownership and leasing.

## Guardrails

- Do not require the user to type `/skill` or know capability names.
- Do not deep-load the entire catalog "just in case."
- Do not treat missing metadata as proof that capability does not exist; perform targeted discovery.
- Do not create a skill before checking installed, repo-local, plugin, MCP, connector, and tool capability.
- Do not let research replace implementation progress on already-covered portions of the task.
- Do not auto-install, publish, or externally mutate capability without the governing authorization path.

## References

- `references/research-table.md`
- `references/research-agent-contract.md`

New Skill Unlocked: Omni Skill
Omni Skill Leveled up to 1
