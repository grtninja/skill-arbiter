---
name: starframe-quest-avatarcore-embodiment
description: Run the AvatarCore UE5 embodiment quest: bridge pairing, event queue, expression/animation, and in-engine proof under the critic rule.
---

# AvatarCore Embodiment Quest

This skill is a **candidate**. It must be audited and admitted before it is treated as a default chain step.

New Skill Unlocked: starframe-quest-avatarcore-embodiment
starframe-quest-avatarcore-embodiment Leveled up to 1

## Immutable upstream evidence

The quest definition is the plugin source at
`plugins/quest-chains/avatarcore-embodiment/1.0.0/chain.json`.
That file is immutable: never edit it in place. A changed quest ships as a new
version directory (for example `1.0.1`), never as a mutation of `1.0.0`.
Admission binds the source hash of the version directory through the standard
managed-plugin admission path — this quest is no different than any other plugin.

## Workflow

Execute the master loop against the chain.json checkpoints in order. Every
checkpoint carries a status of `pending`, `done`, `failed`, or `skipped`;
advance only on recorded evidence.

1. **receive_task** — `receive-task`: take the operator's embodiment objective
   through skill-hub and record the task packet (intent, repo, branch).
2. **plan** — `plan-run`: split proxy, bridge, and animation/audio into
   parallel lanes with explicit merge criteria.
3. **set_goal** — `set-goal`: set the run goal and pull continuity state
   through request-loopback-resume.
4. **entry_skill** — `entry-skill`: declare the admitted skill chain through
   skill-hub.
5. **chain** — `bridge-pairing`: pair the Unreal bridge session via
   `/v1/avatarcore/bridge/*` and confirm the live heartbeat.
6. **chain** — `event-queue-drain`: push engine events, drain directives, and
   record GuardianTrace NDJSON telemetry.
7. **chain** — `expression-animation-in-engine`: map emotion tags to animation
   states, consume phoneme curves, and capture visible in-engine proof.
8. **fail_closed_or_complete** — `terminal-routing`: record the terminal state.
   Fail-closed is a valid loop terminal but NOT a completion: it routes to
   retry, not to XP. No XP accrues on fail-closed.
9. **recheck — the critic** — `critic-verdict`: the critic verifies the run
   against the chain's completion criteria and records its verdict with
   evidence. The critic pass is necessary but not sufficient for visual
   output — the final gate is Eddie's visual sign-off with the screenshot
   captured, recorded at `avatarcore-embodiment-user-acceptance`. A quest
   completes ONLY when a FULL PLUGIN PROGRESSION earns an ACCEPTABLE CRITIC
   PASS AND Eddie's visual acceptance: the chain must reach the `complete`
   terminal state (not fail-closed), the critic must pass every check in the
   chain's critic block, and Eddie's explicit visual sign-off must be
   recorded with the screenshot captured. No critic pass, no sign-off, no
   completion, no XP.
10. **repeat** — `loop-or-close`: queue the next iteration or close the quest
    with a ledger entry.

## Fail-closed rules

- Fail-closed is honest, not shameful: record the failure stage and the exact
  next repair, then retry through the loop.
- Never convert a fail-closed terminal into a completion to earn XP. The critic
  rejects any run that skips the complete terminal state.
- Never guess bridge, queue, or engine state: use the live heartbeat, queue
  receipts, and telemetry — not assumptions.

## Boundaries

- AvatarCore consumes the shared STARFRAME decision spine; this quest never
  invents a second persona authority or a competing trust pipeline.
- Keep raw user content out of GuardianTrace telemetry; scalar metrics only.
- Branch and PR per the repo contract; no direct pushes to main, no merges
  without Eddie's direction.
- Private repo material stays inside the private boundary.
