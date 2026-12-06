---
name: "skill-mcp-hierarchy"
metadata:
  author: "grtninja"
  canonical_source: "https://github.com/grtninja/skill-arbiter"
description: "Choose the least-privileged proven MCP, app, or connector route that can serve the task, then continue required retrieval, validation, and operator-visible proof. Use when multiple MCP servers or apps are available, when MCP discovery could sprawl, or when tool selection needs a clear authority order."
---

# Skill MCP Hierarchy

Use this skill to keep MCP and app usage focused on the task instead of wandering through every available connector.

## Goal

Pick one authoritative surface at a time, prove what it answers, and continue every retrieval, validation, and operator-visible acceptance step required by the task.

## Hierarchy

1. Start with no MCP by default.
   - Read the workspace, repo docs, config, tests, logs, and current thread context first.
   - If the task is solvable from local files or repo-local commands, stay there.
2. If the user names a surface, honor it.
   - If the request explicitly names GitHub, Linear, Gmail, Google Drive, Figma, PC Control, or another app/MCP surface, use that surface first instead of broad discovery.
3. Otherwise choose one task-authoritative surface.
   - Repo, PR, issue, CI, release, or branch state: use GitHub.
   - Local STARFRAME or workstation runtime state: use PC Control, MetaHarness, or repo-local endpoints before generic MCP discovery.
   - OpenAI product or API guidance: use OpenAI docs only.
   - Design nodes or Figma URLs: use Figma.
   - Mail, calendar, docs, sheets, or slides: use the matching app only.
4. Use discovery only when the task still lacks one needed capability.
   - Use `tool_search`, `mcporter`, or a targeted connector status/list call to find the missing surface.
   - Search for the one needed tool or server, not the full catalog.
5. Broad MCP inventory is a last resort.
   - Only enumerate multiple MCP servers when the task is explicitly about MCP configuration, missing connectors, broken discovery, or tool-surface governance.

## Stop Rules

- Every MCP or app call must answer one concrete question tied to the task.
- Do not enumerate all available MCP servers "just in case."
- Do not open a second surface when the first one already provides enough evidence.
- Do not mix unrelated apps into the same lane.
- If two surfaces disagree, keep the fresher authoritative one and only escalate enough to resolve the conflict.

## Task Routing Cheatsheet

- Coding bug in a repo:
  stay in the repo first; do not start with MCP discovery.
- Public PR or issue work:
  use GitHub first; skip unrelated apps.
- Local runtime or continuity repair:
  use PC Control, MetaHarness, current repo contracts, and live local endpoints first.
- MCP config mismatch or missing tool:
  use `codex-config-self-maintenance` plus the relevant config or one targeted discovery surface.
- Skill discovery or marketplace curation:
  use one skill-market surface only when the task is actually about finding skills.

## Output Contract

State:

1. which surface was chosen first
2. why it is authoritative for this task
3. which surfaces were intentionally skipped
4. what exact condition would justify escalating to discovery

## References

- `references/mcp-hierarchy-checklist.md`

## Loopback

If the chosen surface does not answer the task:

1. state the unanswered question explicitly
2. choose one next surface that can answer only that question
3. stop again after that evidence arrives
4. if the routing is still ambiguous, loop back through `$skill-hub`
