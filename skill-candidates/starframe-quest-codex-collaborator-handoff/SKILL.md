---
name: starframe-quest-codex-collaborator-handoff
description: Run the Codex Collaborator handoff quest: context action, MCP repair, receipt-verified delivery under the critic rule.
---

# Codex Collaborator Handoff Quest

This skill is a **candidate**. It must be audited and admitted before it is treated as a default chain step.

New Skill Unlocked: starframe-quest-codex-collaborator-handoff
starframe-quest-codex-collaborator-handoff Leveled up to 1

## Immutable upstream evidence

The quest definition is the plugin source at
`plugins/quest-chains/codex-collaborator-handoff/1.0.0/chain.json`.
That file is immutable: never edit it in place. A changed quest ships as a new
version directory (for example `1.0.1`), never as a mutation of `1.0.0`.
Admission binds the source hash of the version directory through the standard
managed-plugin admission path — this quest is no different than any other plugin.

## Workflow

Execute the master loop against the chain.json checkpoints in order. Every
checkpoint carries a status of `pending`, `done`, `failed`, or `skipped`;
advance only on recorded evidence.

1. **receive_task** — `receive-task`: take the operator's handoff objective
   through skill-hub and bind it to machine identity and audit reference.
2. **plan** — `plan-handoff`: split the context action, the repair action, and
   the verify lanes.
3. **set_goal** — `set-goal`: set the expected repair outcome and receipt
   identity, and pull continuity state through request-loopback-resume.
4. **entry_skill** — `entry-skill`: declare the admitted skill chain through
   skill-hub.
5. **chain** — `prepare-context-action`: prepare the context action plan from
   current evidence. Never guess ChatGPT state.
6. **chain** — `mcp-repair-action`: submit the repair through the healthy
   admitted route; if PC Control is down, write the immutable request to the
   durable local queue instead of losing it.
7. **chain** — `verify-receipts`: verify delivery state, receipts, and queue
   replay against actual tool output; the operator surface must show the true
   dispatch/queued/delivered state.
8. **fail_closed_or_complete** — `terminal-routing`: record the terminal state.
   Fail-closed is a valid loop terminal but NOT a completion: it routes to
   retry, not to XP. No XP accrues on fail-closed.
9. **recheck — the critic** — `critic-verdict`: the critic verifies the run
   against the chain's completion criteria and records its verdict with
   evidence. A quest completes ONLY when a FULL PLUGIN PROGRESSION earns an
   ACCEPTABLE CRITIC PASS: the chain must reach the `complete` terminal state
   (not fail-closed), and the critic must pass every check in the chain's
   critic block. No critic pass, no completion, no XP.
10. **repeat** — `loop-or-close`: queue the next iteration or close the quest
    with a ledger entry.

## Fail-closed rules

- Fail-closed is honest, not shameful: record the failure stage and the exact
  next repair, then retry through the loop.
- Never convert a fail-closed terminal into a completion to earn XP. The critic
  rejects any run that skips the complete terminal state.
- A queued repair is not a delivered repair: queue state and delivery state are
  separate, and only receipts prove delivery.

## Boundaries

- Repair requests stay bound to the local machine identity and the
  account-bound local environment; keep them inside the private boundary.
- Preserve active VS Code windows and Codex chats during recovery; restarts
  happen only on the operator's exact scoped request or a proven owned repair.
- Branch and PR per the repo contract; no direct pushes to main, no merges
  without Eddie's direction.
- Public branch publication and public PR activity stay in the exact
  public-action approval lane.
