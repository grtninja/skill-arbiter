---
name: starframe-quest-nemoclaw-secure-run
description: Run the NemoClaw secure-run quest: sandbox posture, managed inference route, verified reachability under the critic rule.
---

# NemoClaw Secure Run Quest

This skill is a **candidate**. It must be audited and admitted before it is treated as a default chain step.

New Skill Unlocked: starframe-quest-nemoclaw-secure-run
starframe-quest-nemoclaw-secure-run Leveled up to 1

## Immutable upstream evidence

The quest definition is the plugin source at
`plugins/quest-chains/nemoclaw-secure-run/1.0.0/chain.json`.
That file is immutable: never edit it in place. A changed quest ships as a new
version directory (for example `1.0.1`), never as a mutation of `1.0.0`.
Admission binds the source hash of the version directory through the standard
managed-plugin admission path — this quest is no different than any other plugin.

## Workflow

Execute the master loop against the chain.json checkpoints in order. Every
checkpoint carries a status of `pending`, `done`, `failed`, or `skipped`;
advance only on recorded evidence.

1. **receive_task** — `receive-task`: take the operator's secure-run objective
   through skill-hub; record the target host, blueprint, and policy tier.
2. **plan** — `plan-run`: split onboarding, sandbox posture, and managed
   inference lanes.
3. **set_goal** — `set-goal`: set the acceptance bar (agent reachable with the
   hardened blueprint active) and pull continuity state through
   request-loopback-resume.
4. **entry_skill** — `entry-skill`: declare the admitted skill chain through
   skill-hub.
5. **chain** — `sandbox-posture`: complete guided onboarding and apply the
   hardened blueprint; evidence all four policy domains (filesystem, network,
   process, inference).
6. **chain** — `managed-inference-route`: route inference through the managed
   lane and prove the agent is reachable in the Web UI or terminal TUI.
7. **fail_closed_or_complete** — `terminal-routing`: record the terminal state.
   Fail-closed is a valid loop terminal but NOT a completion: it routes to
   retry, not to XP. No XP accrues on fail-closed.
8. **recheck — the critic** — `critic-verdict`: the critic verifies the run
   against the chain's completion criteria and records its verdict with
   evidence. A quest completes ONLY when a FULL PLUGIN PROGRESSION earns an
   ACCEPTABLE CRITIC PASS: the chain must reach the `complete` terminal state
   (not fail-closed), and the critic must pass every check in the chain's
   critic block. No critic pass, no completion, no XP.
9. **repeat** — `loop-or-close`: queue the next iteration or close the quest
   with a ledger entry.

## Fail-closed rules

- Fail-closed is honest, not shameful: record the failure stage and the exact
  next repair, then retry through the loop.
- Never convert a fail-closed terminal into a completion to earn XP. The critic
  rejects any run that skips the complete terminal state.
- NemoClaw is alpha software; interfaces may change. Pin the exact release
  under test and never claim a newer interface works without re-running the
  posture proof.

## Boundaries

- No host filesystem or network exposure beyond what the explicit policy
  allows. Any policy weakening is a fail-closed event, never a silent change.
- This quest runs the third-party NemoClaw reference stack (NVIDIA, open
  source); it does not fork it, relicense it, or push changes upstream without
  the operator's explicit direction.
- Keep run notes, blueprint versions, and policy choices recorded; alpha
  behavior drift is expected and must be re-proven per release.
