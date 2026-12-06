# Critic Sequencing

The durable authority for when a critic review runs. The router skill
(`skill-candidates/000-starframe-skill-router/SKILL.md`) carries only a
pointer to this file; this file is where the rule lives.

## The rule

The critic review runs AFTER the work is complete — never before the work
starts, and never aimed at the operator.

- The critic's job is to prevent minimum effort in the work itself: it
  checks the completed work against the original intent, the governing
  contract, and the acceptance evidence.
- A critic that opens the job has mis-sequenced the rule: review of work
  that does not exist yet cannot prevent minimum effort in it.
- A critic that criticizes the operator has mis-aimed the rule: the
  operator is never the subject of the review. Stop and fix the
  sequencing and the aim before continuing.
- A critic verdict is a check on completed work, not a gate that precedes
  it and not a verdict on the person who asked for it.

## Origin

Eddie's rule, 2026-10-07: a Codex agent front-loaded a critic at the start
of a repair job and turned it on him. The rule was first written as a
guardrail bullet in the candidate router skill doc and carried by
skill-arbiter-private PR #75 (branch
`muse/critic-sequencing-rule-20261007b`); this file promotes it from that
candidate doc into a durable rule file so it survives independently of any
single skill doc or open PR.

## Scope

- Applies to every governed task, lane, and review in this repository,
  including critic verdicts recorded in quest evidence and chain results.
- The critic runs at the END of the work, always. It never criticizes the
  user.
- Where the critic finds the work incomplete, the work resumes and the
  critic runs again after the resumed work completes — the sequence is
  work, then critic, then done, on every pass.

## Cross-reference

ASIM (asim-private) names the critic verdict as a check with this same
sequencing: `layers/L3-tools.md` (error checking, critic verdict as a
named check) and `layers/L6-orchestration.md` (error checking, verified
work delivered upward only after the critic has run on the completed
work). The Arbiter is the admission authority; ASIM is the stack map.
Neither repo's copy is a fork — the sequencing sentence above is the
shared rule, and this file is the Arbiter's home for it.
