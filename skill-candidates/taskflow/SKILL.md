---
name: taskflow
description: Coordinate durable STARFRAME multi-step local-agent work with owner context,
  hook evidence, child tasks, waits, and proof gates.
metadata:
  author: grtninja
  canonical_source: https://github.com/grtninja/skill-arbiter
  third_party_reference: OpenClaw public-shape rewrite; local reference path redacted
---

# TaskFlow

Use this skill when Eddie asks for work that must outlive one prompt, one local-agent run, one heartbeat, or one validation pass.

This is the STARFRAME local rewrite of the OpenClaw TaskFlow pattern. It is not a direct upstream install. It maps the pattern onto Eddie's existing local surfaces: `<CODEX_WORKSTREAM_ROOT>`, PC Control local-agent chat-run ledgers, harness hooks, Skill Arbiter, and Windows-hidden/no-focus validation.

## Owns

- One durable flow id and owner/request origin.
- Current step, lane status, blocker state, and next action.
- Child tasks such as local-agent runs, hook probes, third-party intake scans, validation runs, or merge-preflight checks.
- Evidence artifacts that prove capability, not just PR existence.
- Wait states for human authorization, stack bring-up, model/GPU runtime validation, or external review.

## Does not own

- Business logic for a repo feature.
- Permission to start visible shells, restart stack surfaces, or run public actions.
- Skill admission by itself; new/changed skills still require `skill-auditor` and `skill-arbiter-lockdown-admission`.

## Workflow

1. Create or resume a flow state under a Windows-visible workstream path.
2. Record the governing request, active repo/surface, live constraints, and acceptance gates.
3. Split the job into child tasks only when each child has a clear owner, write scope, and proof output.
4. Run child work through governed local surfaces first: hooks, local-agent chat runs, PC Control, Skill Arbiter, and hidden/no-focus validation.
5. Move to `waiting` only when there is a real external gate such as Eddie authorization, stack bring-up authorization, or an unresolved review.
6. Do not mark complete until the proof gate succeeds and the next open-work recheck is recorded.

## Minimal state shape

```json
{
  "flow_id": "starframe-flow-YYYYMMDD-HHMMSS",
  "owner": "Eddie",
  "request": "short exact request",
  "active_lane": "implementation|validation|packaging|merge-cleanup|waiting",
  "current_step": "next concrete step",
  "children": [],
  "evidence_paths": [],
  "blocked_on": null,
  "next_recheck": "ZZ. ALWAYS RECHECK THE OPEN WORK AND LOOK FOR MORE TO DO"
}
```

## STARFRAME gates

- Use Windows-visible paths for final evidence and state.
- Preserve hidden/no-focus shell constraints when Eddie may be gaming.
- Keep PRs as packaging only after capability exists.
- Keep local GPU/model/agent proof separate from static code proof.
- If the stack is intentionally down, record what is validated offline and exactly what needs authorized bring-up.

## Related skills

- `request-loopback-resume` for deterministic resume mechanics.
- `heartbeat-governor-modulation` for active-thread continuation.
- `local-compute-usage` for local-first runtime proof.
- `skill-auditor` and `skill-arbiter-lockdown-admission` for skill admission.
