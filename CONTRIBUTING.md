# Contributing

## Development setup

Requirements:

- Python 3.10+
- Git
- Windows host
- `pywebview>=5.0` for the embedded desktop shell

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Apply high effort and thorough reasoning across implementation, tests, documentation, generated artifacts, release metadata, privacy, provenance, and operator-visible acceptance.

Run the complete applicable validation set:

```bash
./scripts/install_local_hooks.sh
python scripts/arbitrate_skills.py --help
python scripts/nullclaw_agent.py --help
python scripts/ensure_nullclaw_agent.py --status-only --json
python scripts/check_wsl_stack_parity.py --json
python scripts/audit_live_codex_capability_surface.py --help
python scripts/audit_repo_skill_admission_parity.py --help
python scripts/validate_repo_skill_candidates.py --help
python scripts/validate_managed_plugin_overlays.py --help
python scripts/validate_skill_metadata_compatibility.py --help
python scripts/reconcile_plugin_validator_compatibility.py --help
python scripts/validate_local_skill_aliases.py --help
python scripts/migrate_skill_frontmatter_metadata.py --help
python scripts/audit_village_tool_workshop.py --help
python scripts/detect_paradox_conflicts.py --help
python scripts/generate_skill_catalog.py
python scripts/generate_skillhub_alignment.py
python scripts/check_private_data_policy.py
python scripts/check_external_review_hygiene.py
python scripts/check_public_release.py
python -m pytest -q tests/test_capability_packs.py
pytest -q
python -m py_compile scripts/arbitrate_skills.py scripts/audit_live_codex_capability_surface.py scripts/audit_repo_skill_admission_parity.py scripts/audit_village_tool_workshop.py scripts/detect_paradox_conflicts.py scripts/migrate_skill_frontmatter_metadata.py scripts/reconcile_plugin_validator_compatibility.py scripts/validate_managed_plugin_overlays.py scripts/validate_repo_skill_candidates.py scripts/validate_skill_metadata_compatibility.py scripts/validate_local_skill_aliases.py scripts/check_private_data_policy.py scripts/check_external_review_hygiene.py scripts/check_public_release.py scripts/generate_skill_catalog.py scripts/nullclaw_agent.py scripts/ensure_nullclaw_agent.py scripts/check_wsl_stack_parity.py scripts/nullclaw_desktop.py scripts/prepare_release.py scripts/check_release_hygiene.py skill_arbiter/about.py skill_arbiter/candidate_parity.py skill_arbiter/candidate_validation.py skill_arbiter/external_review_hygiene.py skill_arbiter/frontmatter_migration.py skill_arbiter/local_skill_aliases.py skill_arbiter/meta_harness_policy.py skill_arbiter/paradox.py skill_arbiter/plugin_compatibility.py skill_arbiter/plugin_overlays.py skill_arbiter/skill_metadata_compat.py skill_arbiter/tool_workshop.py skill_arbiter/public_readiness.py skill_arbiter/self_governance.py
```

Add every task-relevant regression, integration, runtime, installer, lifecycle, and operator-visible check beyond this baseline.

## Desktop application flow

Use this required lifecycle:

1. desktop application visible;
2. local agent attached or started;
3. self-checks complete;
4. inventory refreshed;
5. operator actions enabled.

Keep Continue and Copilot documented as local-agent surfaces with visible action-state parity and a native operator workflow.
Keep trusted folders, local-subagent state, reasoning visibility, the sustained patience window, the continuous-completion doctrine, and the sustained-runtime law explicit in operator-facing documentation.
Use the complete governance chain: `skill-hub`, `request-loopback-resume`, `skill-common-sense-engineering`, `usage-watcher`, `skill-cost-credit-governor`, and `skill-trust-ledger`.
When active task semantics disagree, bind the newest explicit owner instruction and insert `paradox-conflict-resolver` before repository implementation; stale contradictory state must be retired rather than carried as a compatibility fallback.

Use the canonical shell-free Windows desktop launcher:

```powershell
wscript.exe //B //Nologo .\scripts\launch_security_console.vbs
```

Use the PowerShell helper from an already-open developer shell:

```powershell
.\scripts\start_security_console.ps1
```

Release-ready startup presents the expected desktop window and preserves a clean operator desktop.

For WSL Codex lanes, keep the private loopback agent available through the repository-owned helper:

```bash
python scripts/ensure_nullclaw_agent.py --json
```

This is the tracked compatibility path for `127.0.0.1:17665`.

Install branded desktop and Start-menu shortcuts with:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install_security_console_shortcut.ps1
```

## Release procedure

For release-impacting changes:

```bash
python scripts/prepare_release.py --part patch
```

Then update `CHANGELOG.md` so it describes the shipped runtime and documentation changes accurately.

## Private-source workflow

This repository is the private source of truth for `skill-arbiter`.

- Use `origin` as the private GitHub repository.
- Use `public-mirror` as the downstream public repository or worktree.
- Land and validate changes here first.
- Export the approved public-shape subset through `python scripts/export_public_mirror.py --validate`.
- Use this command for an Eddie-authorized public pull request:

```bash
python scripts/export_public_mirror.py --validate --pr-only --branch <branch> --public-action-approval EDDIE_APPROVES_PUBLIC_PR:<repo>:<base>:<branch>
```

- Add `--request-codex-review --codex-review-approval EDDIE_APPROVES_PUBLIC_CODEX_REVIEW:<repo>:<branch>` when Eddie separately authorizes that exact review trigger.
- Run the public and privacy gates in `public-mirror` before public branch publication.
- Use public pull requests for public updates and merge after GitHub checks, Codex review, and Eddie's acceptance gates.
- Keep `skill_arbiter/private/`, `tests/private/`, raw private evidence, and every entry in `public/export-exclude.txt` inside the private boundary.

See `docs/PUBLIC_EXPORT_WORKFLOW.md` for the binding export sequence.

## Privacy and public shape

- Use approved placeholders for private repository names, usernames, user paths, host profiles, and workstation topology.
- Keep raw host evidence in ignored local state.
- Keep private identifiers, secrets, absolute private paths, and host-specific evidence inside the private repository boundary.
- Keep capability-pack templates public-shape and store private instances and lease evidence under excluded private surfaces.
- Describe evaluation and preview as inspection; active issuance requires a matching repository-owned private instance and task envelope. The owning runtime executes the lease and returns direct adjudicated receipts.

Run these gates:

```bash
python scripts/check_private_data_policy.py --staged
python scripts/check_private_data_policy.py
python scripts/check_external_review_hygiene.py
python scripts/check_public_release.py
```

## Pull requests

Before opening a pull request:

1. Synchronize runtime, tests, documentation, generated references, configuration, governance, and release metadata.
2. Run the complete validation block and every task-relevant additional check.
3. Regenerate `skill-catalog.md` and `references/skill-catalog.md`.
4. Update scope and policy documentation for behavioral changes.
5. Update release metadata for release-impacting changes.
6. Include exact risk, provenance, lifecycle, and acceptance evidence for:
   - quarantine behavior;
   - source-trust changes;
   - local-compute or GPU-scheduling policy, including live inventory or `<HOST_PROFILE_ID>` placeholder proof;
   - local advisor behavior;
   - loopback API changes;
   - public-release readiness;
   - public-shape and maintainer attribution.
7. Preserve built-in VS Code and Codex skills as additive upstream baseline inventory.
8. Update export workflow documentation and verify the matching public-mirror synchronization plan for public-bound changes.
9. Private-repository PRs must update `docs/SCOPE_TRACKER.md` completion % (per-feature rows, rollup, machine ownership, why/when, update log); no private-repository merge without the completion % being current. Public-mirror PRs instead describe their scoped completion impact and validation evidence in the PR body. The private tracker is excluded from public export: public contributors must not create or copy it or disclose private ownership mapping.

For external contributor pull requests and skill-governing Markdown:

1. Treat `skill-candidates/**/SKILL.md` and adjacent references as behavior-governing surfaces.
2. Keep workflow, package, runtime, configuration, script, and secret-bearing integration changes inside a maintainer-requested scope.
3. Update the source of truth and regeneration path together with every generated artifact.
4. Require human review for wording that changes triggers, descriptions, scope boundaries, loopback behavior, escalation, approval semantics, examples, or host and runtime assumptions.
5. Keep governed repository surfaces aligned with the approved local review and provenance chain.

For defender-first third-party contribution lanes:

1. Route work through `skill-hub` and `request-loopback-resume`.
2. Run `white-hat` before and after meaningful edits.
3. Inspect open issues, open pull requests, and maintainer comments before creating a submission.
4. Keep contribution ledger and quest evidence current.
5. Use maintainer-first remediation and coordinated disclosure for validated vulnerabilities.

For recursive private-stack improvement:

1. Start in the owning private repository or runtime surface.
2. Keep external lessons in candidate state through maintainer-safe validation.
3. Validate each lesson against live repository, validator, test, and runtime evidence.
4. Update the owning private configuration, rules, prompts, code, or governance surface.
5. Propagate the approved lesson through every affected private first-party surface after the owner surface is updated.
6. Record promotion in quest or ledger evidence.
7. Repeat `candidate -> validate -> promote -> ledger`.
8. Use Daily Pulse as an internal candidate-generation signal alongside live repository evidence and current ledger support.
9. Keep propagation private-first and prepare a public-safe export through Eddie's explicit scoped authorization.
10. Keep personal-life, employment, and desktop-local consulting context inside its explicitly authorized local lane.

## Skills and sources

For new or changed skill-governance surfaces:

- run the complete supply-chain checks;
- keep `references/third-party-skill-attribution.md` aligned;
- keep `references/OPENCLAW_NULLCLAW_THREAT_MATRIX_2026-03-11.md` aligned when source risk posture changes;
- keep `references/vscode-skill-handling.md` aligned when baseline or overlay handling changes;
- keep `references/skillhub-alignment-matrix.md` and `references/skillhub-source-ledger.md` aligned when SkillHub intake posture changes;
- run `scripts/audit_village_tool_workshop.py` for shared plugin, MCP, service, lease, resource-fabric, or duplicate-worker changes;
- pair unit tests with exact admission, lifecycle, and runtime evidence;
- implement persistent runtime changes in the owning runtime repository while this repository validates hash-bound contracts and evidence.

## Security

Follow `SECURITY.md` for security findings and coordinated disclosure.

## High-effort completion gate

- Optimize for completion, maximum useful effort, thorough reasoning, durable implementation, and complete affected-surface coverage.
- Reserve completion for exact-head proof, synchronized artifacts, current privacy and security evidence, restored capability, and operator-visible acceptance.
- Recheck open work after each validation cycle and continue through every authorized task-relevant item.
