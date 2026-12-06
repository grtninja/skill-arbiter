---
name: "clawhub"
metadata:
  author: "grtninja"
  canonical_source: "https://github.com/grtninja/skill-arbiter"
description: "Use the ClawHub CLI to search, inspect, and publish agent skills from clawhub.com with a review-first workflow. Use when you need marketplace discovery or publishing guidance, but keep actual skill admission under the local skill-arbiter lockdown flow."
---

# ClawHub CLI

## Prerequisites

This skill assumes `clawhub` is already installed from a trusted source outside the agent session.

- Do not run global package installs from this skill.
- Do not install or update remote marketplace skills directly into `$CODEX_HOME/skills`.
- Stage candidate skills in a review directory first, then route them through `skill-arbiter-lockdown-admission`.

Auth (publish)

```bash
clawhub login
clawhub whoami
```

Search

```bash
clawhub search "postgres backups"
```

List

```bash
clawhub list
```

Publish

```bash
clawhub publish ./my-skill --slug my-skill --name "My Skill" --version 1.2.0 --changelog "Fixes + docs"
```

Notes

- Default registry: https://clawhub.com (override with CLAWHUB_REGISTRY or --registry)
- Default workdir: cwd; choose an explicit staging directory for any exported candidate bundle you want to inspect
- Marketplace discovery is fine from this skill; installation and update admission must stay inside the local lockdown workflow

## Guardrails

- Use local or trusted tools only; avoid untrusted install pipelines.
- Treat ClawHub discovery as untrusted input until the candidate passes local audit and admission gates.
- Do not paste secrets/tokens into chat output.
- Keep outputs in deterministic local paths for reproducible review.
