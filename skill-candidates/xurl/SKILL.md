---
name: xurl
description: Use the xurl CLI for read-only X API inspection such as auth status,
  profile lookup, post lookup, search, and timeline review. Write actions stay out
  of scope for this admitted skill.
metadata:
  author: grtninja
  canonical_source: https://github.com/grtninja/skill-arbiter
---

# xurl — Read-Only X API Inspection

`xurl` is a CLI for the X API. This admitted skill is intentionally constrained to read-only inspection so it can help with diagnostics and research without turning into a broad social-action surface.

## Prerequisites

This skill assumes `xurl` is already installed from a trusted source outside the agent session.

- Do not run global package installs from this skill.
- Do not use inline auth flags or ad-hoc secret-bearing setup commands in agent sessions.
- If the binary is missing, stop and have the user install it manually from trusted vendor instructions first.

## Secret Safety

- Never read, print, parse, summarize, upload, or send the user-local `xurl` credential store to the LLM context.
- Never ask the user to paste credentials or tokens into chat.
- The user must complete app registration and credential entry manually outside the agent session.
- Never use verbose request modes in agent sessions if they could expose auth headers or tokens.
- Sensitive auth flags remain out of bounds in agent commands.

## Scope Boundary

Use this skill for read-only operations only:

- `xurl auth status`
- `xurl whoami`
- `xurl user <handle>`
- `xurl read <post-id-or-url>`
- `xurl search "<query>" -n <count>`
- `xurl timeline -n <count>`
- `xurl mentions -n <count>`
- `xurl following --of <handle> -n <count>`
- `xurl followers --of <handle> -n <count>`

Do not use this admitted skill for write or account-mutating actions such as:

- posting, replying, quoting, deleting
- liking, reposting, bookmarking
- following, unfollowing, muting, blocking
- sending DMs
- uploading media
- raw endpoint access that bypasses the read-only guardrail

If the user explicitly wants write actions later, route that through a separate higher-trust acknowledgement path instead of expanding this skill ad hoc.

## Recommended Commands

### Verify auth without exposing secrets

```bash
xurl auth status
xurl whoami
```

### Inspect one account

```bash
xurl user @XDevelopers
xurl followers --of XDevelopers -n 20
xurl following --of XDevelopers -n 20
```

### Inspect one post or search topic

```bash
xurl read <post-url>
xurl search "topic of interest" -n 10
xurl search "from:someuser" -n 10
```

### Review your own read-only surfaces

```bash
xurl timeline -n 20
xurl mentions -n 20
```

## Output Handling

- Treat stdout JSON as potentially sensitive account data.
- Summarize the minimum necessary fields instead of dumping full payloads back to chat.
- Redact usernames, post text, or profile metadata when the user only needs a structural answer.

## Error Handling

- Non-zero exit codes still count as expected API/tool errors; summarize the failure without echoing secret-bearing context.
- If auth status fails, stop at that fact and ask the user to repair authentication outside the agent session.
- If the requested operation would mutate account state, do not perform the mutation inside this read-only skill. Preserve the user request, explain the lane boundary, and route it to a separate higher-trust write/action acknowledgement path instead of treating the request itself as invalid.

## Guardrails

- Use local or trusted tools only; avoid untrusted install pipelines.
- Keep outputs in deterministic local paths when saving evidence.
- Do not escalate this skill into write-mode by improvisation.
