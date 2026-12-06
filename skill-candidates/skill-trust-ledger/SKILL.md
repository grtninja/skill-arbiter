---
name: "skill-trust-ledger"
metadata:
  author: "grtninja"
  canonical_source: "https://github.com/grtninja/skill-arbiter"
description: "Keep a local reliability ledger for skills using recorded outcomes and arbiter evidence. Use when deciding whether to trust, restrict, or block skills over time."
---

# Skill Trust Ledger

Use this skill to preserve operational memory and avoid repeating past failure patterns.

## Workflow

1. Record outcome events after meaningful runs.
2. Ingest `skill-arbiter` evidence JSON after admissions.
3. Record workflow lessons that caused skill curation, including the source repo/PR, affected skill, and whether the lesson was admitted, deferred, or rejected.
4. Generate periodic trust-tier reports.
5. Use tiers to guide invoke/disable policy.

## Record Event

```bash
python3 "$CODEX_HOME/skills/skill-trust-ledger/scripts/trust_ledger.py" \
  --ledger ~/.codex/skills/.trust-ledger.local.json \
  record \
  --skill repo-b-mcp-comfy-bridge \
  --event success \
  --source manual \
  --note "Pilot run clean"
```

## Ingest Arbiter Evidence

```bash
python3 "$CODEX_HOME/skills/skill-trust-ledger/scripts/trust_ledger.py" \
  --ledger ~/.codex/skills/.trust-ledger.local.json \
  ingest-arbiter \
  --input /tmp/repo-b-mcp-comfy-bridge-arbiter.json
```

## Record Skill-Curation Lesson

```bash
python3 "$CODEX_HOME/skills/skill-trust-ledger/scripts/trust_ledger.py" \
  --ledger ~/.codex/skills/.trust-ledger.local.json \
  record \
  --skill github-pr-private-merge-preflight \
  --event warn \
  --source pr-review \
  --note "curation: current-head Codex review evidence must include top-level PR comments"
```

## Report Tiers

```bash
python3 "$CODEX_HOME/skills/skill-trust-ledger/scripts/trust_ledger.py" \
  --ledger ~/.codex/skills/.trust-ledger.local.json \
  report \
  --window-days 90 \
  --min-events 2 \
  --json-out /tmp/skill-trust-report.json \
  --format table
```
## Scope Boundary

Use this skill only for the `skill-trust-ledger` lane and workflow defined in this file and its references.

Do not use this skill for unrelated lanes; route those through `$skill-hub` and the most specific matching skill.

## References

- `references/ledger-workflow.md`
- `references/scoring-contract.md`

## Loopback

If this lane is unresolved, blocked, or ambiguous:

1. Capture current evidence and failure context.
2. Route back through `$skill-hub` for chain recalculation.
3. Resume only after the updated chain returns a deterministic next step.
