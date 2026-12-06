---
name: "skill-arbiter"
author: "grtninja"
canonical_source: "https://github.com/grtninja/skill-arbiter"
description: "Run the local NullClaw host security app for skill governance, curated-source discovery, guarded threat suppression, and self-governance on Windows hosts."
---

# Skill Arbiter

Use this skill when the work requires:

- live skill inventory and source reconciliation
- OpenClaw / NullClaw source-risk review
- VS Code/Codex built-in baseline drift checks
- Codex app / VS Code / GitHub Copilot instruction-surface interop checks
- local Codex config and loopback LM Studio advisor checks
- stale or untracked Python detection
- quarantine/admission decisions
- public-shape privacy validation
- self-governance of this repo and its release artifacts
- ownership/legitimacy vetting for installed, candidate, and official baseline skills
- governed capability-pack composition, task-scoped executable leases, direct skill invocation receipts, and execution adjudication
- paradoxical, self-defeating, or stale semantic conflict detection and repair

## Packaged plugin entrypoint

This repository also ships a focused, skill-only Codex plugin package:

- manifest: `.codex-plugin/plugin.json`
- distributable skill: `skills/skill-arbiter-governance/SKILL.md`

The root skill remains the authoritative repo-operations workflow. The packaged skill provides the narrower inventory, provenance, admission, quarantine, and capability-governance interface. Do not represent the loopback HTTP API as MCP until a real adapter passes the repository's authorization, privacy, provenance, and operator-control gates.

## Run

Install desktop launcher dependencies when using the managed security-console startup flow:

```bash
cd apps/nullclaw-desktop
npm install
```

Open the desktop app for developer/debug work:

```bash
python scripts/nullclaw_desktop.py
```

Open the desktop app through the accepted no-shell Windows launcher:

```powershell
wscript.exe //B //Nologo .\scripts\launch_security_console.vbs
```

Run the local loopback agent without the desktop shell:

```bash
python scripts/nullclaw_agent.py
```

Refresh the machine-generated catalog:

```bash
python scripts/generate_skill_catalog.py
```

Run the public-shape gate:

```bash
python scripts/check_private_data_policy.py
```

Run the public-release gate:

```bash
python scripts/check_public_release.py
```

## Behavior

1. Open the desktop shell first.
2. Attach or start the loopback agent.
3. Run privacy and self-governance checks.
4. Refresh the full skill/source inventory.
5. Surface the layered operator flow: startup, critical queue, active finding, mitigation, then evidence layers.
6. Keep destructive actions operator-confirmed.
7. Keep audit events in local state, not repo-tracked files.
8. Use a loopback LM Studio coding model for short coding-security guidance, preferring local Qwen when available.
9. Surface public support and security links as copy-only actions, not browser launches.
10. Keep subagent delegation local-first: use healthy local OpenClaw-compatible lanes before cloud sidecars, and keep cloud sidecars on the lower-cost bounded worker tier while preserving the admitted high-reasoning profile unless the operator explicitly chooses otherwise.
11. Treat no-shell desktop launch acceptance as mandatory: no empty `cmd.exe`, `powershell.exe`, or `pwsh.exe` windows may flash or remain open during startup.
12. Treat local-compute GPU scheduling guidance as evidence-driven: use live
    inventory or `<HOST_PROFILE_ID>` placeholders in repo-tracked docs, and keep
    private host topology in local evidence only.
13. When governed work is substantial, record it as a quest with steps, checkpoints, deliverables, and evidence so the full request-to-result path stays human-readable and feeds cumulative agent progression.
14. Treat capability packs as the task-authority layer above admitted skills:
    normalize public templates, keep private instances under the private
    boundary, validate composition risk, issue the exact task-scoped lease,
    execute through PC Control or the owning runtime, and reconcile direct
    execution receipts back into usage, trust, and quest progression.
15. When current code, configuration, tests, docs, skills, or generated surfaces disagree, run `paradox-conflict-resolver` before normal implementation continues. Eddie's newest explicit instruction is the active task's authoritative semantic state; stale contradictory state is blocking and must converge on that instruction or, where it is silent, the current canonical source.

## Local advisor

Default local advisor configuration (direct LM Studio authority; model selection is explicit):

```bash
$env:NULLCLAW_AGENT_BASE_URL="http://127.0.0.1:1234/v1"
$env:NULLCLAW_AGENT_MODEL="<OPERATOR_SELECTED_MODEL>"
$env:NULLCLAW_AGENT_ENABLE_LLM="1"
```

The advisor must remain local-only by default and must use the operator-selected model from the live runtime registry; this skill does not hard-code a model ID or silently choose a fallback.
Treat `http://127.0.0.1:1234/v1` as the operator-selected local-model front door (PAIR cluster entry) and final-generation authority when enabled. Treat `http://127.0.0.1:9000` as the MX3/OpenJarvis device, telemetry, and compatibility service role only; it is never model authority or a model fallback. Treat `http://127.0.0.1:2337/v1` as the explicitly selected hosted lane when active.
For multimodal requests that require an admitted MX3-owned semantic, perception, or DFP stage, that stage runs before final Qwen generation through the PAIR front door at `1234/v1`; the LM Studio engines behind PAIR on `:1235+` are never addressed directly. Text-only and other capability-owned routes do not detour through MX3. Skill Arbiter governs skill admission and route evidence; it does not replace the inference owner.

Subagent policy:

- The user chooses the operating mode; arbiter recommendations do not override operator intent.
- Healthy local subagents should be used first for quick bounded tasks.
- Cloud subagents should default to the cheaper bounded worker tier with the admitted high-reasoning profile; do not translate lower cost into Luna low.
- Main expert threads preserve the currently selected owner-lane model and reasoning contract throughout the objective. This skill records that selection without changing it. Lower-cost policy belongs to explicitly admitted worker/subagent sidecars, admitted local models remain the first route where capable, and the selected route remains bound to current evidence.
- Main expert reasoning remains at its assigned level while usage reset and economy mode shape batching and support capacity. The governed tier policy uses `gpt-5.6-sol` for the Main-Arbiter/critical-owner class, `gpt-5.6-terra` for standard experts, and `gpt-5.6-luna` for bounded worker/subagent lanes; current evidence continues to bind the live posture.
- Treat Main-Arbiter as a role invariant whose live instance is proven. When no instance is live, follow Eddie's latest scoped authorization and deterministic repository gates while preserving cross-task model and reasoning ownership.
- Fast mode is not part of the governed default path.

Live Codex capability audits must use `scripts/audit_live_codex_capability_surface.py` after app/plugin/model-catalog updates. The audit includes nested local skills, plugin-contributed namespaced skills, configured skill paths, MCP command/cwd paths, GPT-5.6 profile parity, duplicate names, managed-plugin source risks and admitted overlays, and dynamic custom-tool-output trust checks. It never authorizes deletion or disabling. Validate source-hash-bound plugin overlays with `scripts/validate_managed_plugin_overlays.py`; managed cache files remain immutable upstream evidence.

Upstream skill metadata that extends the strict core frontmatter schema must use
`scripts/validate_skill_metadata_compatibility.py` and a source-controlled
profile. Preserve generated/template provenance and keep schema compatibility
separate from hook, command, tool, agent, network, or trust admission.
Whole-plugin checks must run the official bundled validators first and may then
use `scripts/reconcile_plugin_validator_compatibility.py` for recognized
current vendor-schema extensions. Unknown enabled-plugin failures remain
blocking, and no compatibility result grants runtime or tool admission.

Divergent `.system`/local raw-name collisions must use
`scripts/validate_local_skill_aliases.py` and
`starframe-local-skill-alias-governance`. Keep the `.system` name canonical,
relocate the complete local overlay to a matching namespaced folder, and
validate candidate exclusions/overrides before touching live paths. Identical
compatibility mirrors may remain only while their registered hashes and path
sets stay identical. Never delete or disable a skill to resolve discovery.

Shared tools must use `agentic-village-tool-workshop` and
`scripts/audit_village_tool_workshop.py`. Skills, plugins, MCPs, local services,
and databases are workshop inventory leased to agents, not agent-owned assets.
Keep one canonical worker while capacity remains; require measured demand for
expansion, repair before replacement/forging, isolate secrets and namespaces,
and validate signed lab evidence without restarting the active runtime owner.

## Guardrails

- Do not launch an external browser as part of the normal app flow.
- Do not auto-install from unvetted third-party sources.
- Do not publish raw host evidence into repo-tracked files.
- Do not disable built-in VS Code/Codex skills to make overlays work.
- Do not edit `.system` files or replace a complete local skill folder with a
  partial candidate when resolving a name collision.
- Do not create one MCP/plugin/local-service worker per agent when a canonical
  workshop worker can serve logical leases within measured capacity.
- On Eddie's machine, local `skill-arbiter` loading must resolve to the private authoring repo, not the downstream public mirror or a detached public-shaped copy.
- Do not push public branches, open public PRs, push the public mirror, or trigger public bot reviews unless Eddie explicitly approves that exact public action first.

## Related references

- `BOUNDARIES.md`
- `SECURITY.md`
- `references/skill-catalog.md`
- `references/skill-vetting-report.md`
- `references/vscode-skill-handling.md`
- `references/usage-chaining-multitasking.md`
- `references/live-codex-capability-surface-audit.md`
- `references/mx3-first-lmstudio-qwen-pipeline.md`
- `references/OPENCLAW_NULLCLAW_THREAT_MATRIX_2026-03-11.md`
- `docs/CAPABILITY_PACKS.md`

## Codex Security Protocol Enforcer vNext

Skill Arbiter Private now includes a candidate enforcement lane for agent accountability, not just skill admission: `skill-candidates/codex-security-protocol-enforcer`. This lane investigates expert-thread regressions, issues FINES, applies the three-strike/probation model, recommends heartbeat consequences for major infractions, syncs redacted cost metadata to Finance, and watches itself.


Skill Arbiter, Codex Security, and PC Control together form the STARFRAME investigative tribunal for expert-thread accountability.
