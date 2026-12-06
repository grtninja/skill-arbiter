---
name: starframe-quest-shockwave-deployment
description: Run the Shockwave deployment quest: portable defaults check, reference deploy, preflight acceptance under the critic rule.
---

# Shockwave Deployment Quest

This skill is a **candidate**. It must be audited and admitted before it is treated as a default chain step.

New Skill Unlocked: starframe-quest-shockwave-deployment
starframe-quest-shockwave-deployment Leveled up to 1

## Immutable upstream evidence

The quest definition is the plugin source at
`plugins/quest-chains/shockwave-deployment/1.0.0/chain.json`.
That file is immutable: never edit it in place. A changed quest ships as a new
version directory (for example `1.0.1`), never as a mutation of `1.0.0`.
Admission binds the source hash of the version directory through the standard
managed-plugin admission path — this quest is no different than any other plugin.

## Workflow

Execute the master loop against the chain.json checkpoints in order. Every
checkpoint carries a status of `pending`, `done`, `failed`, or `skipped`;
advance only on recorded evidence.

1. **receive_task** — `receive-task`: take the operator's deploy objective
   through skill-hub; record the deploy target and the explicit override set.
2. **plan** — `plan-deploy`: split the portability check, the reference
   deploy, and the acceptance lanes.
3. **set_goal** — `set-goal`: set the acceptance bar
   (`operator_visible_proof=true`) and pull continuity state through
   request-loopback-resume.
4. **entry_skill** — `entry-skill`: declare the admitted skill chain through
   skill-hub.
5. **chain** — `portable-defaults-check`: verify tracked config is
   localhost-first; reject any baked reference-host values. Reference values
   enter only through explicit env overrides, never by editing committed files
   in place.
6. **chain** — `reference-deploy`: deploy to the admitted reference target
   using the declared overrides.
7. **chain** — `acceptance-proof`: run the preflight target-host acceptance
   gate and capture operator dashboard proof at the target display profile.
8. **fail_closed_or_complete** — `terminal-routing`: record the terminal state.
   Fail-closed is a valid loop terminal but NOT a completion: it routes to
   retry, not to XP. No XP accrues on fail-closed.
9. **recheck — the critic** — `critic-verdict`: the critic verifies the run
   against the chain's completion criteria and records its verdict with
   evidence. The critic pass is necessary but not sufficient for visual
   output — the final gate is Eddie's visual sign-off with the screenshot
   captured, recorded at `shockwave-deployment-user-acceptance`. A quest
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
- Repo tests passing are not target-host acceptance; only the preflight
  acceptance packet proves the reference host.

## Boundaries

- Never silently depend on one PC, one car, or one profile. Committed defaults
  stay localhost-first and portable.
- Shockwave is read-only driver-assist: no vehicle-control authority, no CAN
  writes, no autonomy claims. The manual-transmission reference car is an
  operator constraint, not a system license.
- If the local agent loop is unavailable, degrade to the direct local model
  route before any explicitly selected hosted fallback.
- Branch and PR per the repo contract; no direct pushes to main, no merges
  without Eddie's direction.
- Private repo material stays inside the private boundary.
