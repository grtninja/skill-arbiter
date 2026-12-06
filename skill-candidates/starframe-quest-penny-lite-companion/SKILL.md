---
name: starframe-quest-penny-lite-companion
description: Run the Penny Lite companion quest: surface change, LAN phone test, Windows shell acceptance under the critic rule.
---

# Penny Lite Companion Quest

This skill is a **candidate**. It must be audited and admitted before it is treated as a default chain step.

New Skill Unlocked: starframe-quest-penny-lite-companion
starframe-quest-penny-lite-companion Leveled up to 1

## Immutable upstream evidence

The quest definition is the plugin source at
`plugins/quest-chains/penny-lite-companion/1.0.0/chain.json`.
That file is immutable: never edit it in place. A changed quest ships as a new
version directory (for example `1.0.1`), never as a mutation of `1.0.0`.
Admission binds the source hash of the version directory through the standard
managed-plugin admission path — this quest is no different than any other plugin.

## Workflow

Execute the master loop against the chain.json checkpoints in order. Every
checkpoint carries a status of `pending`, `done`, `failed`, or `skipped`;
advance only on recorded evidence.

1. **receive_task** — `receive-task`: take the operator's surface-change
   objective through skill-hub and record the target surface.
2. **plan** — `plan-change`: split server, UI, avatar-state, and test lanes
   with explicit merge criteria.
3. **set_goal** — `set-goal`: set the acceptance bar (operator-visible proof on
   both surfaces) and pull continuity state through request-loopback-resume.
4. **entry_skill** — `entry-skill`: declare the admitted skill chain through
   skill-hub.
5. **chain** — `implement-surface-change`: implement with regression coverage;
   build, lint, and tests pass.
6. **chain** — `lan-phone-test`: run the guarded phone launcher, enforce LAN
   auth, and exercise avatar state transitions on the phone.
7. **chain** — `windows-desktop-acceptance`: run the Windows companion shell at
   target size; prove persona-authority evidence or fail-closed reply
   provenance.
8. **fail_closed_or_complete** — `terminal-routing`: record the terminal state.
   Fail-closed is a valid loop terminal but NOT a completion: it routes to
   retry, not to XP. No XP accrues on fail-closed.
9. **recheck — the critic** — `critic-verdict`: the critic verifies the run
   against the chain's completion criteria and records its verdict with
   evidence. The critic pass is necessary but not sufficient for visual
   output — the final gate is Eddie's visual sign-off with the screenshot
   captured, recorded at `penny-lite-companion-user-acceptance`. A quest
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
- If the persona authority is unreachable, stay fail-closed in reply provenance
  instead of pretending the full personality stack is online.

## Boundaries

- Bind to loopback by default; LAN binding only with the strong token. Never
  expose the server directly to the public internet.
- Codex commands stay off by default; when enabled, they use the repo
  allowlist and every task is logged.
- Private branch plus PR into main; no direct pushes to main, no merges
  without Eddie's direction.
- Private repo material stays inside the private boundary.
