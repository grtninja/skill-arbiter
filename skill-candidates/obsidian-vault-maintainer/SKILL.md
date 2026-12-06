---
name: obsidian-vault-maintainer
description: Maintain Obsidian-friendly STARFRAME vault content with stable wikilinks,
  frontmatter, managed blocks, and safe no-launch defaults.
metadata:
  author: grtninja
  canonical_source: https://github.com/grtninja/skill-arbiter
  third_party_reference: OpenClaw public-shape rewrite; local reference path redacted
---

# Obsidian Vault Maintainer

Use this skill when Eddie explicitly scopes a STARFRAME memory/wiki surface as an Obsidian-friendly vault or asks for Obsidian-safe formatting.

This is a STARFRAME local rewrite of the OpenClaw Obsidian vault maintainer pattern. It does not assume Obsidian is installed, running, visible, or authorized to launch.

## Workflow

1. Confirm the vault root and whether the lane is edit-authorized.
2. Read existing files before modifying them.
3. Preserve stable filenames, frontmatter keys, and `[[wikilinks]]` when already used.
4. Keep generated content inside managed blocks when possible.
5. Avoid destructive renames unless there is an explicit link-repair plan and Eddie authorizes it.
6. Run markdown/frontmatter lint or a dry-run link check when available.
7. Record evidence paths and remaining open questions.

## Frontmatter baseline

```yaml
---
starframe_surface: memory_wiki
evidence_class: source_backed
managed_by: obsidian-vault-maintainer
---
```

## Guardrails

- No visible app launch from this skill.
- No private data export.
- No destructive rename or link rewrite without explicit approval.
- Do not treat rendered Obsidian pages as source authority; source files and repo evidence win.

## Pair with

- `wiki-maintainer` for source-backed content updates.
- `taskflow` for durable multi-step vault cleanup.
- `dataset-provenance-manifest-governance` when vault pages feed training or RAG candidates.
