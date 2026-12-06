---
name: wiki-maintainer
description: Maintain STARFRAME private wiki/memory pages with deterministic managed
  blocks, source-backed claims, and non-destructive updates.
metadata:
  author: grtninja
  canonical_source: https://github.com/grtninja/skill-arbiter
  third_party_reference: OpenClaw public-shape rewrite; local reference path redacted
---

# Wiki Maintainer

Use this skill when maintaining STARFRAME wiki, memory, private repo wiki, or source-backed documentation surfaces.

This is a STARFRAME local rewrite of the OpenClaw memory-wiki maintainer pattern. It is private-stack first and must preserve source provenance instead of turning summaries into authority.

## Source order

1. Eddie's explicit instruction.
2. Current repo contracts, AGENTS, MEMORY, workstreams, and ledgers.
3. Live local runtime evidence when authorized.
4. Third-party references only as cited reference inputs, never private-stack authority.

## Workflow

1. Identify the exact wiki/memory surface and whether edits are authorized.
2. Read current page/content before writing.
3. Keep generated sections inside deterministic managed markers when the surface supports it.
4. Preserve human notes and existing source links.
5. Record source paths, dates, and evidence class for every new claim.
6. Run the narrowest available lint/validation for that surface.
7. Update the active TaskFlow/heartbeat with what changed and what remains.

## Managed block pattern

```markdown
<!-- STARFRAME:BEGIN managed:<block-id> -->
Generated/source-backed content goes here.
<!-- STARFRAME:END managed:<block-id> -->
```

## Guardrails

- Do not overwrite handwritten notes outside managed blocks.
- Do not let wiki summaries outrank fresh repo/runtime evidence.
- Do not expose private paths or internal rationale to public repos.
- Treat Obsidian compatibility as formatting support, not permission to launch apps or rename files.

## Use with

- `taskflow-inbox-triage` for backlog ledgers.
- `local-trace-evidence-correlation` for provenance-heavy changes.
- `docs-alignment-lock` when docs and contracts must stay in sync.
