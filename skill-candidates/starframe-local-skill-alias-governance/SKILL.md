---
name: starframe-local-skill-alias-governance
description: Resolve divergent system and local Codex skill-name collisions additively. Use when a local STARFRAME overlay shares a legacy folder/name with a built-in skill, when duplicate raw names make discovery ambiguous, or when candidate-first relocation must preserve every user skill and its assets without deleting, disabling, or editing the system baseline.
---

# STARFRAME Local Skill Alias Governance

Use this skill to preserve both a current built-in skill and a distinct local
STARFRAME overlay while exposing deterministic, unique skill names.

## Workflow

1. Inventory all `SKILL.md` entrypoints under `$CODEX_HOME/skills` and classify
   duplicate raw names as identical mirrors or divergent collisions.
2. Keep `.system` entrypoints untouched and preserve every local script,
   reference, asset, and history file.
3. Relocate each complete divergent local overlay to a namespaced folder whose
   name exactly matches its namespaced frontmatter name, then give its
   `agents/openai.yaml` an unambiguous display name.
4. Pin system and local source hashes in
   `references/local-skill-alias-registry.json`.
5. Validate candidate trees before apply with `--exclude` for legacy
   entrypoints and `--override` for namespaced candidate files; do not copy or
   rewrite the whole live skills root.
6. Preserve a complete backup, move the complete local tree to the namespaced
   folder, apply the two reviewed metadata files, then run the same validator
   without exclusions or overrides.
7. Re-run Skill Arbiter audit, lockdown admission, live capability inventory,
   and candidate/live parity before closing a collision gap.

## Canonical Commands

Candidate-first validation:

```powershell
python <repo-root>\scripts\validate_local_skill_aliases.py `
  --skills-root "$env:USERPROFILE\.codex\skills" `
  --exclude "imagegen/SKILL.md" `
  --override "starframe-native-imagegen-governance/SKILL.md=<candidate-skill-md>" `
  --override "starframe-native-imagegen-governance/agents/openai.yaml=<candidate-agent-yaml>" `
  --json-out <candidate-report.json>
```

Post-apply validation:

```powershell
python <repo-root>\scripts\validate_local_skill_aliases.py `
  --skills-root "$env:USERPROFILE\.codex\skills" `
  --json-out <live-report.json>
```

## Admission Rules

- A system canonical name must resolve to exactly its registered `.system`
  entrypoint.
- A namespaced local alias must resolve to exactly the namespaced folder with
  the same name.
- Every registered skill and agent metadata file must match its pinned SHA-256.
- Identical compatibility mirrors are allowed only when every registered
  `SKILL.md` remains byte-identical.
- Any new, divergent, or unregistered duplicate fails closed.
- Folder/name mismatch is never relaxed. Candidate relocation must restore the
  current official skill structure where folder and frontmatter name match.

## Guardrails

- Never delete or disable a user skill to resolve discovery ambiguity.
- Never edit `.system` or managed plugin cache files.
- Never replace a local skill folder with a partial candidate copy; relocate or
  copy the complete tree and prove file-count/hash preservation.
- Never strip local policy, scripts, references, or assets merely to match an
  upstream baseline.
- A registry pass proves identity/discovery integrity only. It does not prove
  the skill's runtime output or operator-visible acceptance.

## References

- `references/local-skill-alias-registry.json`
- `references/admission-boundary.md`

## Level Declaration

New Skill Unlocked: starframe-local-skill-alias-governance
starframe-local-skill-alias-governance Leveled up to Level 4
