# Main Expert Reasoning Policy - 2026-06-12

## Binding contract

Main expert threads preserve their assigned model and reasoning posture throughout
the objective. Usage reset, economy mode, budget pressure, usage-watcher
recommendations, cost-governor recommendations, and worker/subagent routing shape
batching and support capacity while the owner posture remains assigned. The active
route is defined by `codex_gpt56_tier_policy.json`: the Main Arbiter and critical
owner lanes use `gpt-5.6-sol` with `ultra`/max reasoning, standard repo experts use
`gpt-5.6-terra` with high reasoning, and bounded workers use `gpt-5.6-luna` with
high reasoning. Admitted local models remain the first route and hosted support
stays inside the governed GPT-5.6 fleet.

## Worker and subagent split

Lower-cost policy applies to workers, subagents, sidecars, and other bounded
support lanes. Those support lanes use lower-cost models with high reasoning or an
explicitly selected Luna xhigh/max posture. They remain separate from the main
expert thread posture and produce substantive bounded work with evidence.

## Admission rule

Skill routing and admission surfaces preserve this split:

- **Main Arbiter / critical owner:** do sustained owner work on `gpt-5.6-sol`
  with `ultra`/max reasoning and report from evidence.
- **Standard repo expert:** use `gpt-5.6-terra` with high reasoning for
  implementation, review, and multi-file debugging.
- **Workers/subagents:** use `gpt-5.6-luna` with high reasoning for bounded
  inventory, classification, formatting, tests, and evidence work, with explicit
  scope and receipts.
- **Usage reset/economy mode:** shapes batching, fanout, and validation budget
  while preserving the main expert reasoning posture.

## Trust-ledger evidence

For private-stack finish lanes, reasoning-posture preservation is a trust-ledger
event: record the configured main expert posture, verify that worker/subagent cost
controls remain scoped to support lanes, and require a real artifact or validation
result before reporting.

Every dispatch record names the task class, selected GPT-5.6 tier, model, reasoning
level, local-first evidence, and any fallback. A complete tier receipt and governed
GPT-5.6 route establish the admission record.
