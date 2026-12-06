---
name: continue-agent-contract-alignment
description: Repair and validate Continue agent-mode behavior on Eddie's machine, including the real tool-call format, visible chat acceptance, session drift, Windows-vs-WSL loopback traps, and safe non-interfering VS Code targeting. Use when Continue is hanging, emitting the wrong tool syntax, failing to surface tool progress, or drifting between visible chat and backend state.
---

# Continue Agent Contract Alignment

Use this skill when Continue is the active local agent surface and its behavior needs to be repaired or validated.

## What This Skill Locks In

1. Continue-visible proof outranks backend-only proof.
2. This machine's Continue Agent mode currently uses Continue system-message tools with XML tool-call syntax.
3. Do not force fenced `tool` blocks on this stack unless the live Continue contract is revalidated and changed.
4. Windows-host loopback is authoritative for Continue surfaces; WSL `127.0.0.1` may be a false negative.
5. Do not interfere with Eddie's active editor window when another VS Code surface is available or required.

## Acceptance Bar

Do not claim Continue works unless at least one of these is true:

- the visible Continue chat shows the task or tool activity Eddie expects
- the matching `.continue/sessions/*.json` file mutated with the expected user/assistant turn
- a targeted screenshot proves the Continue pane, input surface, or tool response changed as intended

Backend-only health on `11420`, `9550`, or `9000` is supporting evidence, not completion.

## Tool-Call Contract

Continue docs for Agent mode on this machine indicate system-message tools, which means XML tool-call syntax is valid and expected.

Use exactly one tool call per response:

No-arg tool:

```xml
<tool_call>
<function=tool_name>
</function>
</tool_call>
```

Tool with arguments:

```xml
<tool_call>
<function=tool_name>
<parameter=arg_name>
value
</parameter>
</function>
</tool_call>
```

Do not mix prose after an active XML tool call.

## Windows-First Evidence Path

Check these first:

- `http://127.0.0.1:11420/health`
- `http://127.0.0.1:11420/api/agent/capabilities`
- `$env:USERPROFILE\.continue\sessions`
- `$env:USERPROFILE\AppData\Roaming\Code\User\workspaceStorage`
- `$env:USERPROFILE\.continue\config.ts`
- `$env:USERPROFILE\.continue\rules`

If WSL probes fail on `11420`, `9010`, or other Windows-host local surfaces, re-run the probe through PowerShell before drawing conclusions.

## Visible-Surface Workflow

1. Identify the exact VS Code window or Continue pane Eddie wants used.
2. Avoid the active editor window if Eddie says not to touch it.
3. Prefer Continue's own focus command path over blind clicking:
   - `Ctrl+L` maps to `continue.focusContinueInput`
4. After focus, verify the Continue pane actually appeared before sending any prompt.
5. After sending, verify the new Continue session artifact or screenshot evidence.

## Common Failure Signatures

- Raw XML appears in chat:
  - may be valid Continue tool syntax
  - check whether Continue executed it or merely surfaced it
  - confirm current local rules are not contradicting Continue's real tool handshake
- `Continue your response exactly where you left off:` loops:
  - treat as session contamination
  - inspect `.continue/sessions` and current rules before resubmitting
- GPU activity with no visible chat:
  - inspect the visible Continue pane, session JSON, and targeted screenshots
- WSL says loopback failed but Windows is healthy:
  - trust the Windows-host probe for Continue surfaces

## Best-Fit Companion Skills

- `$local-compute-usage`
- `$multitask-orchestrator`
- `$codex-cross-window-steering`
- `$docs-alignment-lock`

## Loopback

If Continue is still unresolved:

1. record which visible surface was targeted
2. record which session file changed or did not change
3. record whether the failure is parser, routing, focus, or bridge drift
4. route back through the skill arbiter chain before broader recovery
