---
name: "model-usage"
metadata:
  author: "grtninja"
  canonical_source: "https://github.com/grtninja/skill-arbiter"
description: "Summarize local model usage/cost evidence for operator-selected routing; it observes spend and history but never selects or overrides a model."
---

# Model Usage

Use this skill to report model-level usage cost from local CodexBar data. It is an
observation input to the operator-selection-first routing contract, not a model
chooser or a cost-based override.

## Routing contract role

- The operator selects hosted remote, one large local model, or a model in a
  multi-local catalog. This skill records usage evidence for that selection.
- Never infer that the cheapest, most recent, or most used model should replace
  the selection.
- Tag reports with the observed model and period only. Pair it with
  `local-ai-gpu-vram-governor` for current load/VRAM evidence and
  `model-route-selection` for the final deterministic route record.
- During `gaming-safe` or `low-vram`, report the observed cost/history normally;
  do not recommend loading, unloading, or replacing models.

## Workflow

1. Load cost data from `codexbar cost --format json` or from a saved JSON file.
2. Choose `current` for the most recent model signal, or `all` for aggregate breakdown.
3. Emit text or JSON output for downstream planning docs.
4. Feed this output into `usage-watcher` and `skill-cost-credit-governor` when needed.

## Current Model Summary

```bash
python3 "$CODEX_HOME/skills/model-usage/scripts/model_usage.py" \
  --provider codex \
  --mode current
```

## Full Model Breakdown

```bash
python3 "$CODEX_HOME/skills/model-usage/scripts/model_usage.py" \
  --provider codex \
  --mode all \
  --format json \
  --pretty
```

## File/Stdin Input

```bash
python3 "$CODEX_HOME/skills/model-usage/scripts/model_usage.py" \
  --provider claude \
  --input /tmp/codexbar-cost.json \
  --mode all
```

## Guardrails

- Use local input only in this lane.
- Do not commit raw usage exports that include personal metadata.
- Keep derived summaries in JSON/text artifacts under `.tmp/` for reproducible review.

## Scope Boundary

Use this skill only for model-level usage summarization.

Do not use this skill for billing exports, payment actions, or account mutation.

## References

- `references/codexbar-cli.md`
