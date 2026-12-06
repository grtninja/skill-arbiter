# Outcome semantics contract

Skill Arbiter historically records compact outcome strings such as `success`, `partial`, `blocked`, and `failed`. That is stable API surface, but upgraded local agents and third-party-reference parity work need more explicit delivery semantics so a completed API call is not mistaken for a successfully delivered result.

## Contract

Every routed quest or collaboration write may attach an `outcome_semantics` object next to the stored `quest` or `event` payload.

Fields:

- `scope`: owning surface, such as `quest` or `collaboration`
- `outcome`: the existing normalized outcome string
- `delivery_state`: `succeeded`, `partial`, `blocked`, `failed`, or `unknown`
- `submit_state`: `submitted`, `partial`, `blocked`, `failed`, or `unknown`
- `delivery_succeeded`: true only for `success`
- `terminal`: true when the lane has reached a terminal state
- `needs_follow_up`: true for partial, blocked, and failed outcomes
- `has_final_outcome`, `has_deliverables`, `has_evidence`: evidence-shape flags for ledger and local-agent UI
- `deliverable_count`, `evidence_count`: bounded counts for confidence/UI handling

## Why this exists

This mirrors the OpenClaw-style distinction between a request being accepted, an action being submitted, and a delivery actually succeeding. Local Qwen agents, Codex connector review surfaces, Dreams collectors, and PR-governance tools should rank outcomes by `delivery_succeeded` and `needs_follow_up`, not by HTTP success alone.

## Private-stack usage

- Success means the requested result landed and has evidence.
- Partial means useful work landed but follow-up remains.
- Blocked means the lane was stopped by a policy, dependency, or missing authority gate.
- Failed means the requested action did not produce the intended result.

Do not collapse blocked or failed records into success just because the local API wrote an event row.
