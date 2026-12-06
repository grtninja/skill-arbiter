---
name: 000-starframe-skill-router
description: Use first on STARFRAME tasks when Codex's fixed skills-metadata budget may omit installed skills. Resolve required skills and managed-plugin overlays from exact local paths, load only the smallest task-specific chain, and never treat catalog truncation as proof that a skill is missing.
---

# STARFRAME Skill Router

Use this skill before declaring any tool or skill missing.

## Workflow

1. Treat Windows as authoritative: `$CODEX_HOME\skills`.
2. Route the task through `omni-skill` without requiring the user to type `/skill` or know capability names. Omni inventories task-relevant skills, plugins, MCPs, connectors, tools, and local services; it deep-loads only the smallest complete capability stack.
3. Resolve a named local skill at `<skill-root>\<skill-name>\SKILL.md`.
4. Read only the selected skill and its explicitly required references.
5. Use current `skills/list` evidence for plugin skills; UI omission is not filesystem absence.
6. Before a managed plugin with a known gap, run `starframe-managed-plugin-admission` and use its mapped overlay.
7. If Codex discovers an upstream skill but the strict core validator rejects additive metadata or UTF-8 content, run `starframe-upstream-skill-metadata-compatibility`; preserve the source and never strip metadata merely to make validation green.
8. If a current `.system` skill and preserved local overlay expose the same raw name, run `starframe-local-skill-alias-governance`; keep the system name canonical and relocate the complete local overlay to a matching namespaced folder without deleting or disabling either skill.
9. If exact path and live skills evidence both fail, let Omni classify the capability gap. A material `partial`, `missing`, or `ambiguous` capability spawns Omni's dedicated research sub-agent and flows through adopt/adapt/create, validation, admission, and retry before the task is declared blocked.

## Mandatory Core Paths

- `omni-skill`
- `skill-hub`
- `request-loopback-resume`
- `skill-common-sense-engineering`
- `skill-enforcer`
- `skill-trust-ledger`
- `skill-auditor`
- `skill-arbiter-lockdown-admission`
- `local-compute-usage`
- `operator-intent-consistency-gate`
- `starframe-managed-plugin-admission`
- `starframe-upstream-skill-metadata-compatibility`
- `starframe-local-skill-alias-governance`

## Managed Plugin Overlay Routes

- `codex-security:triage-finding` -> `starframe-codex-security-triage`
- Superpowers dispatch/plan/review skills -> `starframe-superpowers-local-agent-evidence`
- `openai-developers:openai-api-troubleshooting` -> `starframe-openai-api-troubleshooting`
- `plugin-eval:improve-skill` -> `starframe-managed-plugin-admission` plus the current local `.system/skill-creator/SKILL.md`

## Guardrails

- Critic sequencing: the critic review runs AFTER the work is complete —
  never before the work starts, and never aimed at the operator. Authority:
  `references/critic-sequencing.md`.
- Do not delete, disable, or mass-edit skills to fit metadata limits. A complete hash-bound local relocation is allowed only through `starframe-local-skill-alias-governance` while every local artifact is preserved.
- Do not edit managed plugin caches to make an overlay pass.
- Do not scan `.codex` or drive roots broadly; use exact paths and bounded inventory artifacts.
- Preserve config, sessions, history, auth, prompts, and active app processes.
- Do not create a new skill merely because it is absent from the truncated metadata view; Omni must first check admitted installed, repo-local, plugin, MCP, connector, and tool capability.

## Acceptance

A routed skill is usable when its exact entrypoint parses and its required tool and evidence surfaces pass a bounded probe. Managed-plugin routes additionally require a source-hash-bound admitted overlay. Omni-routed gaps additionally require a disposition plus validation/admission evidence before the parent task retries the unresolved boundary.
