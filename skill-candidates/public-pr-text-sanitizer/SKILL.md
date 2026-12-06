---
name: public-pr-text-sanitizer
description: Sanitize public third-party PR titles, bodies, comments, and review replies before posting or editing. Use when preparing public PR text, refreshing third-party contribution ledgers, responding to review bots, or converting private STARFRAME/Codex evidence into public-safe repo-native wording.
---

# Public PR Text Sanitizer

Use this skill before any public or third-party PR body, issue comment, review reply, or bot-trigger comment is posted or edited.

## Authority and boundary

1. Eddie's private machine evidence, PC Control PRs, STARFRAME/PennyGPT rationale, local workstreams, private repo paths, and multi-machine Codex coordination stay internal unless Eddie explicitly approves a public-safe export.
2. Public contribution text must be explainable from public repo facts only:
   - the public diff,
   - public issue/review context,
   - public CI/checks,
   - official public docs,
   - repo-relative validation commands.
3. Never include machine-specific local paths such as `%USERPROFILE%`, WSL scratch paths, private worktree roots, internal branch rationale, or private audit artifact paths in public text.
4. Do not trigger public review bots unless the repo already proves that exact bot trigger works on the current repo/head.

## Required workflow

1. Identify the public surface: PR body, issue comment, review reply, or bot trigger.
2. Build the public-safe claim from public evidence only.
3. Run sanitizer checks over the draft text before posting or editing.
4. Replace local paths with repo-relative commands.
5. Replace private/internal rationale with public docs or public CI evidence.
6. If the sanitizer finds a high finding, do not post. Rewrite and re-run.
7. Record sanitizer evidence in the private contribution ledger or workstream.

## Blocked patterns

- `%USERPROFILE%`, `%USERPROFILE%`, `/mnt/c/Users/Eddie`, `/home/eddie`, `.codex/worktrees`, `.codex/workstreams`
- private machine names or internal coordination labels
- STARFRAME/PennyGPT private governance rationale
- PC Control private PR links unless Eddie explicitly approves public export
- unpublished private repo paths, client material, adult/private reference material, tokens, secrets, or credentials

## Maintainer-fit coupling

If a repo rejects public best-practice hardening after long review lag, record that as private maintainer-fit evidence. Do not argue in public comments. Future scouting should downscore or avoid that repo unless Eddie overrides.

## Commands

```bash
python3 scripts/sanitize_pr_text.py --input draft.md --json-out sanitizer.json --fail-on-high
```

## Output contract

A completed pass records:

- input surface type,
- high/medium/low findings,
- candidate replacements,
- final public-safe text path or confirmation,
- private ledger/workstream evidence path.

If sanitizer evidence is missing, public PR text is not ready.
