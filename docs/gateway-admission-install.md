# Gateway admission install (ASIM R5 — OpenClaw gateway)

Status: **code + tests ready; host-side install still owed.** Until the
steps below are performed on the gateway host and a host receipt exists,
the OpenClaw gateway bypass is **documented, not closed** (see ASIM
`field-evidence/boundary-violations.md`). Do not describe it as closed
before that receipt.

## Problem

The Arbiter's automatic routing runs as a Codex `UserPromptSubmit` hook
and as an MCP server. The OpenClaw gateway's agent host runs neither
hook, so today nothing stops it from invoking a skill that was never
admitted. This install gives that host an admission gate using only
surfaces that already exist in this repo: the stdio MCP server and a
stdio JSON gate. No gateway API is invented here, and no live gateway
is touched by this change.

## What the gate decides

Admission = presence in an admitted installed/plugin root
(`skills/`, codex-installed, agents-installed, or an explicit extra
root), exactly as the automatic router defines it. Repository
candidates (`skill-candidates/`) are not admitted until admitted and
installed. The gate fails closed: an unknown skill, an empty catalog,
or a gate error is a denial, and a denial means the skill **must not
run** — degraded, warned-about, or otherwise. A verdict the host ignores
is a banner, not a gate, and does not close the bypass.

## Install on the gateway host

1. Check out this private repo on the gateway host (same branch as this
   PR until it merges, then `main`). Note the checkout path as
   `<ARB>` below. Nothing in this procedure writes to the gateway's
   agent configuration on its behalf — the operator performs step 2.
2. Register the Arbiter MCP server with the gateway host's MCP
   configuration (stdio transport):
   - command: `python3 <ARB>/scripts/skill_router_mcp.py`
   - environment: `SKILL_ARBITER_PLUGIN_ROOT=<ARB>`,
     `SKILL_ARBITER_PLUGIN_DATA=<ARB>/.runtime` (or the host's chosen
     data dir).
3. Wire the gate into the host's pre-skill path so that **before any
   skill runs**, the host calls MCP tool `skill_router_gate_skill`
   with the skill name(s), and refuses to run every denied skill.
   Where the host cannot call MCP before a skill runs, it must instead
   spawn the subprocess gate before the skill:
   - command: `python3 <ARB>/hooks/gateway_prompt_gate.py <ARB>`
   - stdin: `{"prompt": "<the turn prompt>", "requested_skills": ["<name>", ...]}`
   - exit `0` = proceed; exit `2` = at least one denial (do not run
     the denied skills); exit `1` = malformed input (treat as denial).
4. After running an admitted skill, record a usage receipt via MCP
   tool `skill_router_record_usage` (session/turn IDs + used skills),
   so a selected-but-unused skill stays visible as non-compliance,
   as it is on the Codex path.

## Verify on the host (receipt owed)

From the gateway host, run both of these and keep the outputs:

1. Gate an admitted installed skill (e.g. one under `<ARB>/skills/`):
   expect `admitted`, exit `0` / `all_admitted: true`.
2. Gate a name that is not installed (e.g. a `skill-candidates/`
   name or a made-up name): expect `denied`, exit `2` /
   `all_admitted: false`, and confirm the host did **not** run it.

The bypass counts as closed only when (a) steps 1–3 are in place on
the gateway host, (b) both verification outputs exist, and (c) a
denied skill was observed being refused, not merely reported. Until
then, every status table must keep the gateway row as
"documented, not closed".

## What this does not cover

LM Studio chat (MCPs off by standing rule, model-server only), Codex /
VS Code baseline skills, direct `:1235` engine calls, ComfyUI, and
cloud chats remain ungoverned. They are named in the ASIM field
evidence; this install closes none of them.
