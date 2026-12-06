# VS Code / Codex Baseline Handling

This repository treats VS Code/Codex built-ins as upstream baseline and overlays repository-owned skills on top.

## Policy

- Built-ins remain enabled.
- `.system` skills remain enabled.
- Overlay candidates are additive.
- This repo does not disable or replace upstream skills to make overlays work.
- Enabled managed-plugin risks are preserved in place and routed through
  source-hash-bound, whitelisted, immutable STARFRAME overlays.
- Divergent `.system`/local raw-name collisions preserve both capabilities: the
  system name stays canonical and the complete local overlay moves to a
  source-hash-bound namespaced folder through
  `starframe-local-skill-alias-governance`.

## Current reconciliation model

The live inventory pipeline checks:

- installed top-level skills in `$CODEX_HOME/skills`
- installed `.system` skills
- overlay candidates in `skill-candidates/`
- official upstream baseline from `openai/skills`
- local Codex configuration in `%USERPROFILE%\\.codex`
- Codex app instruction surfaces via `AGENTS.md`
- VS Code instruction surfaces under `.vscode/`
- GitHub Copilot instruction and prompt surfaces under `.github/`
- curated source references already tracked by the repo

It also tags each skill row with:

- `ownership`
- `legitimacy_status`
- `legitimacy_reason`

so official built-ins, repo-owned skills, and unowned local installs do not collapse into the same trust lane.

The machine-generated catalog is the current inventory reference:

- `references/skill-catalog.md`
- `references/skill-vetting-report.md`

## Recovery flow

When overlays are missing after a host/editor refresh:

1. Open the NullClaw desktop app.
2. Let the app complete:
   - app open
   - agent attach/start
   - self-checks
   - inventory refresh
3. Review missing-overlay and missing-builtin drift in the inventory tables.
4. Restore overlay candidates additively from `skill-candidates/`.
5. Re-run managed-plugin source-hash validation, admission, and source-risk
   review before broad use.
6. Run `scripts/validate_local_skill_aliases.py`; never delete or disable an
   overlay merely because its raw name collides with a current built-in.
7. For shared plugin/MCP services, run
   `scripts/audit_village_tool_workshop.py` against the signed isolated-lab
   receipt. VS Code and Codex Desktop lease the same workshop inventory; neither
   surface owns or silently duplicates the backing worker.

## Current expected counts

These are refreshed by the generated catalog rather than maintained by hand:

- top-level built-ins
- `.system` built-ins
- overlay candidates
- total expected additive inventory

## Guardrails

1. Do not restore unknown third-party content blindly.
2. Do not treat public catalog presence as trusted provenance.
3. Do not use overlay recovery to bypass quarantine or source-risk policy.
4. Keep `references/skill-catalog.md` current after any inventory-affecting change.
5. For local-compute overlays, verify GPU scheduling docs use live inventory or
   `<HOST_PROFILE_ID>` placeholders and do not hard-code private workstation
   topology into repo-tracked guidance.
6. Do not rerun, restart, or edit an active VS Code worker's implementation lane
   from Skill Arbiter. Consume its hash-bound evidence and return admission gaps.
