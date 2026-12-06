---
name: starframe-quest-metaharness-reconcile
description: Run the MetaHarness reconcile quest: state, evidence, cross-agent coordination under the critic rule.
---

# MetaHarness Reconcile Quest

This skill is a **candidate**. It must be audited and admitted before it is treated as a default chain step.

New Skill Unlocked: starframe-quest-metaharness-reconcile
starframe-quest-metaharness-reconcile Leveled up to 1

## Immutable upstream evidence

The quest definition is the plugin source at
`plugins/quest-chains/metaharness-reconcile/1.0.0/chain.json`.
That file is immutable: never edit it in place. A changed quest ships as a new
version directory (for example `1.0.1`), never as a mutation of `1.0.0`.
Admission binds the source hash of the version directory through the standard
managed-plugin admission path — this quest is no different than any other plugin.

## Workflow

Execute the master loop against the chain.json checkpoints in order. Every
checkpoint carries a status of `pending`, `done`, `failed`, or `skipped`;
advance only on recorded evidence.

1. **receive_task** — `receive-task`: take the operator's reconcile objective
   through skill-hub and record the scope.
2. **plan** — `plan-reconcile`: split per-repo adjudication and cross-agent
   coordination lanes.
3. **set_goal** — `set-goal`: set the freshness bar (current exact head, no
   guessed-forward evidence) and pull continuity state through
   request-loopback-resume.
4. **entry_skill** — `entry-skill`: declare the admitted skill chain through
   skill-hub.
5. **chain** — `reconcile-state`: adjudicate each item across the independent
   dimensions (implementation, verification, runtime, operator acceptance,
   release, freshness, final state) using the exact binding vocabulary.
6. **chain** — `bind-evidence`: bind conclusions to evidence trust tiers.
   Stale or conflicted evidence produces an explicit uncertainty state with
   the exact missing evidence and a continuation path.
7. **chain** — `coordinate-agents`: propagate the reconciled state through the
   shared skill quest contract to every participating agent.
8. **fail_closed_or_complete** — `terminal-routing`: record the terminal state.
   Fail-closed is a valid loop terminal but NOT a completion: it routes to
   retry, not to XP. No XP accrues on fail-closed.
9. **recheck — the critic** — `critic-verdict`: the critic verifies the run
   against the chain's completion criteria and records its verdict with
   evidence. A quest completes ONLY when a FULL PLUGIN PROGRESSION earns an
   ACCEPTABLE CRITIC PASS: the chain must reach the `complete` terminal state
   (not fail-closed), and the critic must pass every check in the chain's
   critic block. No critic pass, no completion, no XP.
10. **repeat** — `loop-or-close`: record the ledger promotion or queue the next
    reconcile.

## Fail-closed rules

- Fail-closed is honest, not shameful: record the failure stage and the exact
  next repair, then retry through the loop.
- Never convert a fail-closed terminal into a completion to earn XP. The critic
  rejects any run that skips the complete terminal state.
- Never produce simulation, performance, acceptance, or completion narratives
  for work that did not occur.

## Boundaries

- MetaHarness does not become a second runtime control plane, model router,
  persona implementation, skill firewall, or hardware manager.
- Keep private governance rationale, unpublished behavior, local paths, and
  operator evidence inside the authorized private boundary.
- Use the exact status vocabulary; never substitute generic words like green,
  fixed, live, ready, done, or prototype.
- Branch and PR per the repo contract; no direct pushes to main, no merges
  without Eddie's direction.
