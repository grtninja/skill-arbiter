# Changelog
All notable changes to this project are documented in this file.

## [Unreleased]

### Fixed

- Fail closed when a skill request-neutering audit receives a non-directory
  root or cannot inspect its root, nested paths, or selected text files instead
  of reporting a clean zero-file scan.
- Add a first-class Paradox Conflict Resolver that treats the newest explicit owner instruction as the active task semantic authority, isolates stale/contradictory claim cores, rejects superseded active state, and detects mutually exclusive, missing-requirement, self-negating, and transitive requirement conflicts before normal implementation continues.
- Prevent regenerated skill-census receipts or overlapping same-machine
  coverage from double-counting historical capability evidence. Equivalent
  evidence is idempotent across receipt IDs, adjacent windows remain
  composable, and ambiguous overlaps are excluded with an explicit analytics
  reconciliation record.
- Make native detached NullClaw startup durable and owner-bound: persist the
  launching task, PID, creation time, executable/script fingerprints, launch
  specification, and endpoint; reconcile exact leases after supervisor
  restart; reject PID reuse or ambiguous ownership; and on startup timeout
  terminate only the verified owned tree, wait for exit, verify listener
  release, and persist a cleanup receipt.
- Require every agentic skill, plugin, tool, MCP, worker, automation, launcher,
  and supervisor child to carry a finite or renewable shelf life and a closed
  stop-or-immediate-handoff chain. The NullClaw child now self-expires on lease
  loss or maximum lifetime and records its terminal stop reason.
- Apply the same durable lease, hard shelf, exact process identity, listener
  release, and terminal receipt rules to the WSL/tmux route; refuse unleased or
  cross-owner session cleanup rather than killing by session name alone.
- Materialize the machine lifecycle contract in emitted lease records, bind
  child renewal to lease/owner/process/script/endpoint identity, contain lease
  and receipt paths to the private runtime root, reject traversal and symlink
  aliases, and clean up exact children if readiness persistence fails.
- Bound local-agent request bodies and socket reads, reject work after lease
  expiry, close request admission, and prove a bounded active-handler drain
  before the child records its terminal event.
- Remove numeric-PID and reusable-tmux-name signaling races by pinning each
  owned process to a Windows process handle or Linux/WSL pidfd and targeting
  tmux cleanup through its immutable session ID. If any identity cannot be
  pinned, cleanup fails closed without partially signaling the tree.
- Treat Windows process-handle access denial and other identity-open errors
  as cleanup-incomplete rather than process absence, and never claim a failed
  tmux launch was reaped when no immutable session ID was captured.
### Changed

- Bind the private collaborator authority for Penny: add the private access
  matrix (`config/private_collaborator_access.json`), the detailed private
  collaborator contract (`docs/PENNY_PRIVATE_COLLABORATOR_CONTRACT.md`), and
  generic export-safe collaborator contribution rules in the root `AGENTS.md`.
  Both private files are excluded from public export, with regressions proving
  the exclusion and that no collaborator identity is embedded in root
  guidance. The export-control skill now gates on collaborator-identity and
  authorization-metadata leakage, and the SkillHub alignment generator falls
  back to the repository-owned third-party intake candidate when the skill is
  not installed globally.

## [0.2.66] - 2026-10-20

### Changed

- Align repository-owned private capability issuance fixtures with the active lease expiry contract.
- Cover UTC formats, exact expiry boundaries, conditional active/preview schema validation, and rejection before adjudicated usage or audit writes.
- Document current issuance/adjudication expiry enforcement and separate owning-runtime pre-execution acceptance.

## [0.2.65] - 2026-10-20

### Changed

- Issue hash-bound capability leases only from matching repository-owned private instances; preserve non-executing inline previews.
- Bind quest and direct skill-game rewards to persisted adjudicated execution receipts, successful governance and critic acceptance.
- Preserve shared analytics, neutral optional-report streak behavior and failed-quest evidence; prevent XP overrides from minting rewards or erasing governance penalties.
- Keep reward regression state isolated from operator analytics and ledgers. Absolute lease-expiry enforcement remains a separate follow-on.

## [0.2.64] - 2026-10-02

### Security

- Bump electron 39.8.6 -> 41.10.7 in apps/nullclaw-desktop, resolving 21
  Dependabot alerts (19 electron CVEs; 2 extract-zip highs eliminated —
  electron 41.x replaced extract-zip with @electron-internal/extract-zip).

## [0.2.63] - 2026-10-02

### Changed

- ChatGPT relay: ChatGPT-sourced skill-game docs fixes; fail-closed
  skill audit roots.

## [0.2.62] - 2026-10-02

### Changed

- On-metal fleet: SoundWave as agent-host gateway; Job Object process
  ownership fixes.

## [0.2.61] - 2026-10-02

### Changed

- Meta-harness authority consolidation: merge quest chain definitions
  (33 total chains).

## [0.2.60] - 2026-10-02

### Changed

- Propagate candidate model authority: align skill docs with PAIR topology
  (40 support-repos plugin pack).

## [0.2.59] - 2026-10-02

### Changed

- Complete the local 4B+ model ecosystem across the fleet: Penny private
  collaborator authority — private access matrix, export-safe contract,
  and export-boundary enforcement.

## [0.2.58] - 2026-10-02

### Changed

- Fix shared-host readiness and native Windows credential metadata workflow:
  target-bound Windows Credential Manager metadata adapter for the narrow,
  opt-in `MicrosoftAccount/` separator repair (never reads/exports/rotates
  the credential blob); portable and Windows-native conformance coverage.
## [0.2.57] - 2026-10-02

### Changed

- Automatically route skills, count the full capability chain, and broker
  provider login through 1Password. Resolved pyproject version conflict;
  fixed privacy-gate prose and exact-https contract wording.

## [0.2.56] - 2026-10-02

### Changed

- P0 paradoxical-conflict detection and stale-semantic-state rejection: new
  `skill_arbiter/paradox.py` authority-ranked claim analyzer,
  `scripts/detect_paradox_conflicts.py` CLI, opt-in `--fail-on-semantic-conflict`
  wiring in the admission-parity audit, tests, and full docs lockstep.

## [0.2.55] - 2026-10-02

### Changed

- Harden analytics fingerprints: content-addressed fingerprints (dropped
  `utc_now()`), dedup on non-empty `event_id` in `read_skill_use_events`,
  plus a regression test.

## [0.2.54] - 2026-10-02

### Changed

- Harden the contract cache key: fold overlay mtime/size into the key
  (verified live, no restart needed).

## [0.2.53] - 2026-10-02

### Changed

- Cap the `--preserve-live` size floor at the live baseline, with 2 regression
  tests.

## [0.2.52] - 2026-10-02

### Changed

- Add the Omni router candidate: automatically route skills, count the full
  capability chain.

## [0.2.51] - 2026-10-02

### Changed

- Add 24 quest chains: replaced private repo-name literals
  (<PRIVATE_REPO_A>, <PRIVATE_REPO_B>, <PRIVATE_REPO_C>) with
  `<PRIVATE_REPO_*>` placeholders after the privacy gate failed.

## [0.2.50] - 2026-10-02

### Changed

- Align chain port claims with the PAIR/LM Studio topology: `:1234` is now
  documented as the canonical PAIR-proxied model front door (not a direct
  engine authority), with `:2337` optional/explicitly selected and `:9000`
  MX3 service-role-only, across the affected skill candidates,
  `meta_harness_policy.py`, `public_readiness.py`, and tests.

## [0.2.49] - 2026-10-02

### Changed

- Document the model-route-selection residency fail-closed check in the
  candidate SKILL.md: corrected the script path and rewrote the residency
  sentence for the #57 merge order — the check is the pair-keyed
  `(model_id, route)` membership in `dispatch_context.residency.resident_routes`
  (retired `resident_model_ids` rejected outright), matching #57's selector.

## [0.2.48] - 2026-10-02

### Changed

- Key resident model-route candidates by `(model_id, route)` so fleet identity
  collisions no longer collapse silently; duplicate catalog entries are
  rejected before overwrite (regression covers conflicting quant metadata).
- Bind residency evidence, capacity admission, and capacity leases to the
  selected route and host context; validate selected route identifiers before
  tuple lookup.
- Treat UTC-normalization overflow in host evidence timestamps as invalid
  evidence (selector returns a blocked route instead of raising).
- Isolate legacy backward-compat fixture evaluation behind
  `--test-only-legacy-fixtures`; public `decide()` and the default JSON CLI
  reject `backward_compat_fixture`.
### Added

- Add the platform-native Windows 1Password skill path, preserving the existing
  Unix `tmux` workflow without making `tmux` a Windows dependency.
- Add a target-bound Windows Credential Manager metadata adapter for the narrow,
  opt-in `MicrosoftAccount/` separator repair. The adapter never reads,
  exports, rotates, recreates, or authenticates with the saved credential blob.
- Add portable and Windows-native conformance coverage for exact target/type and
  owner binding, preserve-blob writes, idempotency, redacted output, and
  documented domain-password blob visibility.
- Add complete-tree upstream arbitration and provenance documentation, including
  the published/private candidate revision and license distinction.

### Changed

- Align the packaged plugin manifest with the project release.
- Separate admitted LAN application readiness from same-host model/device probes;
  failed WinRM or optional unloaded feeders no longer reject healthy applications.
- Require selected HTTP application health, reject empty/missing requirements,
  preserve exact probe-host metadata, and validate the installed-layout CLI.
- Bundle the complete repo-owned accounting helper so installed local-compute
  works outside the authoring checkout, and honor `--no-require-vscode` without
  launching a disabled editor probe.
- Preserve complete storage/local-compute skill trees while deriving paths and
  hardware roles from the current host profile, not another workstation's drives.
- Correct the governing root validator and auditor guidance so a valid named
  host profile is accepted without waiving unqualified wrong-root detection.
- Preserve existing trusted-LAN consumers without new credentials, stock-model
  substitutions, LM Studio LAN changes, or coordinator-posting-as-delivery claims.
- Bind Windows credential metadata writes to an independently supplied intended
  owner identifier and synchronize provider discovery with the native workflow.
  No credentials, accounts, services, task settings, or firewall state are changed
  by installing this release.

### Skill progression

- New Skill Unlocked: 1password native Windows metadata workflow.
- 1password Leveled up to 2 (native workflow and independent owner binding).
- New Skill Unlocked: Cybertron shared-host capability validation.
- local-compute-usage Leveled up to 2 (installed runtime and admitted LAN consumers).
- cybertron-fabric-host-ops Leveled up to 2 (capability-specific host checks).
- hard-drive-load-balancing Leveled up to 2 (complete host-profile-aware workflow).

## [0.2.47] - 2026-10-01

### Changed

- Add the `private-repo-contributor` skill candidate: explicitly requested,
  bounded contribution work in private repositories with review/contribution
  mode selection, exact-repository permission verification, matching the
  GitHub integration or local Git tooling to its actual authentication state,
  and cross-machine coordination rules. The candidate and admission-queue
  files are excluded from public export; the skill remains unpromoted and
  uninstalled pending personal-lockdown admission.

## [0.2.46] - 2026-09-30

### Changed

- Remove unused standard-library imports from six skill-candidate files and one
  test file.
- Isolate quest-runtime test XP ledgers in temporary per-test files so the
  test suite does not write to the installed skill ledger.
- Restore exact-head local publication for the private repository's two
  required GitHub status contexts after their local validation plans pass.

## [0.2.45] - 2026-08-28

### Changed

- docs: retain affirmative model contract after main reconciliation
- chore: refresh managed overlay registry for current caches
- skills: require complete validated remediation paths
- fix: reconcile lifecycle and affirmative governance contracts
- Package Skill Arbiter as a governed Codex plugin (#24)
- Document capability-owned MX3 to LM Studio handoff (#23)
- feat: harden skill arbiter controlled resume gates (#20)
- feat: publish core app evidence (#22)

## [0.2.44] - 2026-08-28

### Changed

- docs: adopt affirmative contribution workflow
- docs(skill): adopt affirmative Qwen checkpoint evaluation contract
- docs(skill): adopt affirmative defender-first security contract
- docs(skill): adopt affirmative operator-language refinement
- docs(skill): adopt complete high-effort skill routing
- docs(prose): make habit miner affirmative and high-effort
- docs(skill): replace intent-gate prompting with affirmative exact-deliverable contract
- docs(skill): replace public export prompting with affirmative release contract

## [0.2.43] - 2026-08-23

### Changed

- Added a validated Codex plugin manifest and focused packaged governance skill while preserving the root repo-operations skill as authoritative.

## [0.2.42] - 2026-08-23

### Changed

- Documented the capability-owned MX3 semantic/perception handoff into operator-selected LM Studio Qwen generation without routing text-only model work through MX3.

## [0.2.41] - 2026-08-22

### Fixed

- make direct LM Studio `:1234` the canonical model authority throughout active governance, keep `:2337` optional and explicitly selected, and prevent MX3 `:9000` from re-entering model routing or fallback policy
- clarify that Main-Arbiter is a role invariant whose live instance must be proven, so Eddie-authorized private work is not blocked on a fabricated review receipt when no arbiter task is live
- connect the Skill Arbiter runtime and desktop panel to the loopback PC Control stack-health route by default, preserving explicit endpoint overrides and reporting required-service degradation without importing model or remediation state
- add a WSL-compatible `ensure_nullclaw_agent.py` helper so Codex lanes can
  cheaply verify or start the private loopback Skill Arbiter agent on
  `127.0.0.1:17665`
- add a Skill Arbiter WSL parity wrapper that summarizes PC-Control's local
  skills/plugins/MCP/tooling carryover audit without duplicating the repair
  engine
- upgrade `apps/nullclaw-desktop` from `electron ^35.7.5` to `^39.8.6` to clear the current Dependabot/Electron advisory set for the local security console
- make desktop startup attach against a minimal loopback readiness endpoint so transient advisor/runtime probe failures do not immediately close the Electron shell
- harden local advisor model discovery against loopback connection resets and keep cold-start runtime supervision lighter until the dedicated runtime status lane refreshes
- consolidate the public desktop launch path behind a hidden `pythonw` helper so the VBS/shortcut surface no longer spawns Electron directly during startup
- stop bootstrap-time `git` and trust-ledger subprocesses from flashing visible Windows shells when the loopback agent runs under the no-console desktop backend
- avoid duplicate privacy rescans during startup self-check and public-readiness passes, and move non-essential dashboard panel hydration off the critical startup path
- centralize the hidden Windows subprocess contract in shared runtime/path helpers so startup, release gates, and inventory-side scans reuse one modular no-window implementation
- split inventory, stack-runtime, and agent-server orchestration behind smaller helper modules while keeping the existing test and API entry points stable
- restore the modular desktop UI entry script at `apps/nullclaw-desktop/ui/app.js` so the HTML shell still boots through the current module graph
- require local bearer-token authorization for loopback `POST` mutation routes
  and route desktop mutations through the Electron main-process bridge so
  browser-origin requests cannot invoke destructive local APIs

### Changed

- add a bounded, redacted reachable-Git-history secret scanner and tests with object, finding, subprocess, and wall-time limits
- add the private `storage-runaway-remediation` candidate and admission record for evidence-backed local-AI write-amplification incidents
- backport the accepted public incident-reporting and repeated-compaction evidence set, including its hash-bound SVG, into the canonical private source
- expand the private export denylist for workstation topology, private continuity, persona, and adult/media governance candidates
- split the desktop UI into explicit entry, runtime, DOM, polling, runtime-view, and inventory-view modules so the shell no longer depends on a single monolithic `app.js`
- break inventory and collaboration runtime code into smaller helper modules so meta-harness policy, source/baseline attribution, and collaboration evidence handling stay modular and easier to validate
- add governed capability-pack schemas/templates and a typed dry-run composition layer above individual skills, including fail-closed task narrowing, deterministic policy/skill-lock hashes, catalog/evaluation routes, and preview-only capability leases

## [0.2.40] - 2026-07-03

### Changed

- Add controlled-resume Skill Arbiter governance for local compute, operator-intent fidelity, visible workflow completion, source-rights intake, and media/adult-mode provenance candidates.
- Add request-neutering and local-compute blocker audits so skill admission fails closed on capability-reducing or anti-local-compute drift.
- Add candidate-only WSL skill mirror reconciliation planning and strengthen WSL stack parity reporting without mutating mirrors automatically.
- Refresh generated skill catalog, vetting report, VS Code/Codex skill matrix, and privacy/public-release gates for the current candidate set.

## [0.2.40] - 2026-08-05

### Changed

- Publish distinct Skill Arbiter core-app identity and atomic startup/refresh
  checkpoints in the existing console health-refresh path.
- Record the latest successful LM Studio Qwen handoff, MX3 Tokenlane hardware
  receipt, and source-validated named multiple-input capability with explicit
  provenance and no raw model output.
- Replace the startup error page's dynamic HTML sink with text-only DOM
  rendering and add focused evidence, route, privacy, and checkpoint tests.

## [0.2.39] - 2026-05-28

### Changed

- Add STARFRAME-local skill candidates for browser automation, TaskFlow, TaskFlow inbox triage, Obsidian vault maintenance, and wiki maintenance with redacted reference provenance and no-launch defaults.
- Add an include-untracked privacy scan mode so new skill-candidate trees are checked before admission or public-shape export.
- Add a devcontainer baseline for local Skill Arbiter validation and refresh generated skill catalog, vetting, and VS Code/Codex matrix artifacts.
- Harden Qwen image ComfyUI request tests so WSL-launched validation passes Windows PowerShell-compatible paths.

## [0.2.38] - 2026-05-18

### Changed

- Add local AI GPU VRAM governor skill
- feat(skills): refresh catalog governance and local-compute candidates
- Add explicit outcome semantics to Skill Arbiter records
- Fix local compute governance sync (#15)
- Teach local compute GPU throughput weighting (#14)
- Harden local-only skill orchestration helpers (#13)
- Harden Codex Security private-first findings (#12)
- Harden public export and imagegen skill governance (#11)

## [0.2.37] - 2026-05-15

### Changed

- fix(release): accept sanitized repo-root readiness docs
- fix(skills): satisfy release and privacy gates
- fix(qwen): fail closed on missing staged references
- feat(skills): refresh catalog governance and local-compute candidates
- Add explicit outcome semantics to Skill Arbiter records
- Fix local compute governance sync (#15)
- Teach local compute GPU throughput weighting (#14)
- Harden local-only skill orchestration helpers (#13)

## [0.2.36] - 2026-05-15

### Changed

- fix(skills): satisfy release and privacy gates
- fix(qwen): fail closed on missing staged references
- feat(skills): refresh catalog governance and local-compute candidates
- Add explicit outcome semantics to Skill Arbiter records
- Fix local compute governance sync (#15)
- Teach local compute GPU throughput weighting (#14)
- Harden local-only skill orchestration helpers (#13)
- Harden Codex Security private-first findings (#12)

## [0.2.35] - 2026-05-15

### Changed

- fix(qwen): fail closed on missing staged references
- feat(skills): refresh catalog governance and local-compute candidates
- Add explicit outcome semantics to Skill Arbiter records
- Fix local compute governance sync (#15)
- Teach local compute GPU throughput weighting (#14)
- Harden local-only skill orchestration helpers (#13)
- Harden Codex Security private-first findings (#12)
- Harden public export and imagegen skill governance (#11)

## [0.2.34] - 2026-05-12

### Changed

- Add explicit outcome semantics for quest and collaboration record responses so local agents can distinguish submitted API writes from successful, partial, blocked, or failed delivery.

## [0.2.33] - 2026-05-07

### Changed

- Fix local compute governance sync
- Teach local compute GPU throughput weighting (#14)
- Harden local-only skill orchestration helpers (#13)
- Harden Codex Security private-first findings (#12)
- Harden public export and imagegen skill governance (#11)
- Add WSL NullClaw agent parity helpers (#10)
- Add process policy guard (#9)
- Codify skill curation feedback loop (#8)

## [0.2.32] - 2026-05-02

### Fixed

- keep local-compute probes fail-closed by blocking HTTP redirects and
  revalidating final probe URLs against the loopback allowlist
- remove `npx` from the Playwright safety preflight so runtime detection cannot
  execute repository-local or registry-sourced package code
- prevent code-gap sweeps from reading untracked symlink targets outside the
  scanned repository
- require repo-local prompt files and loopback bridge URLs for local bridge and
  Comfy orchestrator helpers before any HTTP request is issued

## [0.2.31] - 2026-05-01

### Changed

- Harden Codex Security private-first findings
- Finish Codex Security private-first hardening for issue-prompt isolation,
  Python skill-script intake, and generated Markdown catalog escaping
- Harden public export and imagegen skill governance (#11)
- Add WSL NullClaw agent parity helpers (#10)
- Add process policy guard (#9)
- Codify skill curation feedback loop (#8)
- Lock Codex review evidence into private PR skills (#7)
- feat: expand private skill catalog and admission sync (#6)
- feat: add public export tooling and desktop continuity skills (#5)

## [0.2.30] - 2026-04-29

### Added

- add the `continue-agent-contract-alignment` candidate skill for keeping
  Continue local-agent behavior aligned with operator-visible action state and
  repo-owned evidence lanes
- add the `penny-reference-locked-imagegen` candidate skill with batch manifest
  validation, repo-owned runner admission, and protocol notes for reference
  locked image-generation work

### Changed

- extend the public export approval contract so public PR exports and public
  Codex review requests require separate explicit approval tokens
- expand the public export denylist for private-only skill candidates and
  public-only mirrors that must not leak through the private authoring repo
- tighten the `openai-image-gen` skill timeout guidance around preserving the
  active surface and repairing the image lane with evidence instead of broad
  config churn

## [0.2.29] - 2026-04-29

### Changed

- Add WSL NullClaw agent parity helpers
- Avoid literal private parity root
- Use real PC Control parity default
- Use exact tmux session targets

## [0.2.28] - 2026-04-28

### Fixed

- restore the Windows process-policy guard in the private authoring repo before any public export path can reuse it
- block local-only private persona artifacts even when they appear outside the normal private package paths
- make the local operator contract explicit: Eddie's workstation must load `skill-arbiter` from the private repo and public actions require Eddie's exact approval first

### Changed

- Add WSL NullClaw agent parity helpers
- add process-policy HTTP routes, CLI enforcement, scheduled-task helper, and tests in the private lane
- add a backend watchdog to the local desktop shell so the visible security console can recover a dropped loopback agent
- Codify skill curation feedback loop (#8)
- Lock Codex review evidence into private PR skills (#7)
- feat: expand private skill catalog and admission sync (#6)
- feat: add public export tooling and desktop continuity skills (#5)
- catalog: add codex chat history gap audit candidate (#3)
- governance: rescue root main state and add private PR preflight skill (#4)
- feat: harden private skill governance and export workflow (#2)

## [0.2.27] - 2026-04-21
### Fixed

- refresh immutable and whitelisted live skill installs when approved private candidates already exist so VS Code and Codex no longer keep stale overlays after arbitration
- keep generated inventory evaluation and public-readiness surfaces aligned with canonical skill metadata and the private root skill catalog

### Changed

- add canonical author and source metadata across governed private skill surfaces and publish the private root `skill-catalog.md` discovery page
- admit the private skills `openclaw-slash-runtime-parity`, `rollback-regression-triage`, `third-party-pr-radar`, and `skill-mcp-hierarchy`
- regenerate the private skill catalog, vetting report, SkillHub alignment matrix, and VS Code/Codex skill update matrix after the complete audit pass

## [0.2.26] - 2026-04-17

### Changed

- docs: sanitize private PR preflight skill placeholders
- rescue: import root governance and PR template edits
- feat: add public export tooling and desktop continuity skills
- feat: harden private skill governance and export workflow (#2)
- Fix private repo CI and codex-config contract gates
- Bootstrap private-first source repo and white-hat lane
- Fix external review hygiene self-scan
- Harden external skill review hygiene

## [0.2.25] - 2026-04-11

### Fixed

- keep the VS Code/Codex skill matrix in lockstep with the generated live inventory so cleared watchlist skills no longer linger as stale `third_party_watch` rows
- clarify source-level intake posture in the generated catalog so upstream bucket `manual_review` rows are not misread as installed-skill admission failures
- harden third-party contribution handling with private export/readiness gates, CODEOWNERS coverage, and stronger public-shape validation

### Changed

- add private ChatGPT Desktop continuity/direct-ops skills, extraction helpers, and validation coverage for local continuity workflows
- add the private export workflow implementation plus supporting public-readiness tests and docs updates
- refresh governance-chain docs, quest surfaces, candidate-skill attribution, and trusted third-party skill state across the private repo

## [0.2.24] - 2026-04-01

### Fixed

- make public-release readiness fail on untracked publish-surface files so clean checkouts match the audited repo state
- make release-hygiene inspect open working-tree and untracked release-impacting changes instead of only committed diff against merge-base
- historical: tightened meta-harness auditing around the then-current `:9000/:2337` lane map; this was superseded by canonical direct LM Studio authority on `:1234`, optional explicit `:2337`, and service-role-only `:9000`
- lock the public desktop launch contract to shell-free `wscript`/VBS surfaces and treat empty `cmd.exe`/`powershell.exe`/`pwsh.exe` startup flash as a failure

### Changed

- add `skill_arbiter/meta_harness_policy.py` and wire it into public-readiness plus candidate-skill audit flows
- align README, AGENTS, CONTRIBUTING, SKILL, scope docs, and PR checklist around the meta-harness rollout, the no-empty-shell startup rule, and the skill-game being part of the app harness
- update meta-harness-sensitive candidate skills for canonical root, PC Control-first evidence, hosted `:2337` lane authority, and LM Studio `:1234` operator-only guidance
- refresh generated skill catalog and SkillHub alignment artifacts after the curation and publication pass
## [0.2.23] - 2026-03-27

### Fixed

- replace token-shaped secret-hygiene test literals with runtime-generated fixtures so the public repo no longer trips published secret scanning
- treat host-recognized Codex baseline additions as higher precedence than imported third-party attribution so baseline additions are not misclassified as blocked hostile
- reconcile local system baseline additions and third-party candidate suppression in the live inventory so `plugin-creator` and research-only candidates do not inflate active review counts

### Changed

- split `references/vscode-codex-baseline-additions.md` into top-level and system sections so inventory reconciliation can classify both surfaces consistently
- refresh the generated catalog, vetting report, and VS Code Codex matrix to match the corrected live inventory contract

## [0.2.22] - 2026-03-27

### Fixed

- prevent stale loopback GET caching from leaving the embedded desktop on old inventory, skill-game, or collaboration state
- surface skill-game and collaboration refresh failures in the desktop UI instead of silently leaving zero/default placeholders
- switch installed desktop and Start Menu launchers to a silent `wscript` path so the console does not flash empty PowerShell or `cmd` windows on start
- keep rejected hostile third-party candidate stubs out of the active live inventory so the console focuses on installed or reviewable skills instead of archived reject lanes
- keep local advisor selection attached to the first live loopback OpenAI-compatible model lane instead of stalling on one dead default port
- stop external `--source-dir` skills from being treated as repo-owned during lockdown admission unless they really originate from the repo candidate root
- sanitize repo-facing docs and generated SkillHub artifacts away from workstation-specific private paths
- replace blocked marketplace GitHub Actions steps with repo-local shell workflows so CI and secret-scan jobs can start under `allowed_actions=local_only`

### Changed

- admit `cybertron-fabric-host-ops`, `media-workbench-desktop-ops`, `operator-language-humanizer`, `qwen-training-checkpoint-eval`, `qwen-training-desktop-ops`, and `qwen-training-workbench-ops` as repo-owned trusted candidates
- add Cybertron-specific portfolio, progression, and multitasking guidance so admission tooling has an explicit lane for remote-host readiness and offload checks
- add SkillHub Phase 1 discovery-only intake, source reputation ledger, and bounded alignment matrix generation
- add a dedicated `/v1/agent-runtime/status` lane plus live local-supervision tracking for VS Code windows, active tasks, and visible local Qwen/model lanes
- make the README and operator instructions explicit that standalone desktop mode is only partial, and that the app is only fully useful when real Codex or GitHub Copilot-driven work is feeding the interop, collaboration, and skill-learning lanes
- add an explicit AI warning that Codex, Copilot, and other AI agents can make mistakes, so the app must not be treated as infallible ground truth
- update README, scope docs, contribution policy, and security guidance to reflect public-shape constraints and generic local model-host compatibility
- add a repo-local `scripts/check_secret_hygiene.py` gate plus tests, and document the local-only Actions policy in the README

## [0.2.21] - 2026-03-19

### Fixed

- upgrade `apps/nullclaw-desktop` from `electron 31.7.7` to `^35.7.5` to resolve the
  ASAR integrity bypass advisory (`CVE-2025-55305` / `GHSA-vmqv-hx8q-j7mg`)

### Changed

- refresh the desktop app lockfile to the patched Electron runtime and transitive Node
  type dependency set used by the local security console

## [0.2.20] - 2026-03-11

### Changed

- chore: reconcile canonical root skill inventory updates
- Curate router integration skills for MeshGPT and OpenClaw/NullClaw
- chore: harden privacy scan for SSOT references
- fix: remove private SSOT reference from readme
- feat: reconcile third-party skills and chain workflows
- feat: add third-party intake and vetted utility skills
- feat: add cross-repo radar candidate and harden public-shape guardrails
- docs: make VRoid path priority user-profile portable
- feat: ship the Skill Arbiter Security Console desktop UI with embedded about/support and public-release readiness panels
- feat: add loopback about/public-readiness endpoints plus branded icon and shortcut launch surfaces
- docs: align public support, release gating, and startup contract across repo policy files

## [0.2.19] - 2026-03-05

### Changed

- Added new governance skill candidate:
  - `skill-candidates/multitask-orchestrator/`
  - deterministic lane split/merge contract for parallel multi-lane requests.
- Added complete activated-skill chaining audit tooling:
  - `scripts/skill_chain_audit.py` (full coverage mapping for activated skills)
  - `scripts/skill_chain_lean_pack.py` (lean execution pack generation)
- Generated and committed deterministic chain artifacts:
  - `references/complete-activated-skill-chains.md`
  - `references/complete-activated-skill-chains-lean.md`
  - `.tmp/skill-chain-audit-20260305-activated.json`
  - `.tmp/skill-chain-lean-pack-20260305.json`
- Activated `multitask-orchestrator` locally via lockdown admission:
  - `.tmp/arbiter-report-20260305-activate-multitask.json`
- Added explicit third-party attribution pipeline and published matrix:
  - `scripts/generate_third_party_attribution.py`
  - `references/third-party-skill-attribution.md`
  - `.tmp/third-party-attribution-20260305.json`
- Updated lockstep docs for multitasking/lean-chain workflows and third-party attribution requirements:
  - `AGENTS.md`
  - `README.md`
  - `CONTRIBUTING.md`
  - `SKILL.md`
  - `.github/pull_request_template.md`
  - `references/default-skill-system.md`
  - `references/skill-catalog.md`
  - `references/usage-chaining-multitasking.md`
  - `references/recommended-skill-portfolio.md`
  - `references/skill-progression.md`
  - `references/vscode-skill-handling.md`

## [0.2.18] - 2026-03-05

### Changed

- Completed third-party candidate reconciliation into repository overlay:
  - Imported and normalized `58` previously unimplemented candidates from external catalogs into `skill-candidates/`.
  - Added `agents/openai.yaml` metadata and normalized frontmatter for each imported skill.
  - Preserved public-shape/privacy policy by sanitizing user-specific path patterns and removing unsafe pipe-to-shell install text.
- Captured deterministic admission and audit evidence for the full imported set:
  - `.tmp/candidate-reconcile-20260305-complete.json`
  - `.tmp/arbiter-report-20260305-complete.json`
  - `.tmp/skill-audit-imported-20260305-complete.json`
  - `.tmp/skill-installer-plus-plan-20260305-complete.json`
  - `.tmp/skill-installer-plus-admit-20260305-complete.json`
  - `.tmp/usage-analysis-20260305-complete.json`
  - `.tmp/skill-cost-analysis-20260305-complete.json`
  - `.tmp/warm-analysis-20260305-complete.json`
- Updated lockstep documentation for the expanded overlay and reconciliation workflow:
  - `AGENTS.md`
  - `README.md`
  - `CONTRIBUTING.md`
  - `SKILL.md`
  - `.github/pull_request_template.md`
  - `references/default-skill-system.md`
  - `references/skill-catalog.md`
  - `references/usage-chaining-multitasking.md`
  - `references/vscode-skill-handling.md`
  - `references/skill-progression.md`
  - `references/recommended-skill-portfolio.md`

## [0.2.17] - 2026-03-05

### Changed

- Added new intake/governance overlay skill:
  - `skill-candidates/skills-third-party-intake/`
  - `skill-candidates/skills-third-party-intake/scripts/third_party_skill_intake.py`
- Added vetted utility overlay skills sourced from third-party catalog review:
  - `skill-candidates/model-usage/`
  - `skill-candidates/video-frames/`
- Extended default-chain documentation to include third-party skill intake before admission:
  - `AGENTS.md`
  - `CONTRIBUTING.md`
  - `SKILL.md`
  - `references/default-skill-system.md`
  - `references/usage-chaining-multitasking.md`
- Updated public catalog, progression, and PR checklist docs for the new skill set:
  - `references/skill-catalog.md`
  - `references/skill-progression.md`
  - `.github/pull_request_template.md`
  - `README.md`

## [0.2.16] - 2026-02-27

### Changed

- Added missing meta-governance candidate skills:
  - `skill-candidates/skill-hub/`
  - `skill-candidates/skill-enforcer/`
  - `skill-candidates/skill-auditor/`
- Added deterministic skill-audit tooling:
  - `skill-candidates/skill-auditor/scripts/skill_audit.py`
  - `tests/test_skill_audit.py`
- Upgraded repo-specific candidate skills to align with current private-repo policy/runtime behavior:
  - `skill-candidates/repo-b-control-center-ops/SKILL.md`
  - `skill-candidates/repo-b-hardware-first/SKILL.md`
  - `skill-candidates/repo-b-hardware-first/references/strict-commands.md`
  - `skill-candidates/repo-b-mass-index-ops/SKILL.md`
  - `skill-candidates/repo-b-mass-index-ops/references/presets.md`
  - `skill-candidates/repo-b-preflight-doc-sync/SKILL.md`
  - `skill-candidates/repo-b-avatarcore-ops/agents/openai.yaml`
  - `skill-candidates/repo-b-starframe-ops/SKILL.md`
  - `skill-candidates/repo-b-starframe-ops/agents/openai.yaml`
  - `skill-candidates/repo-b-starframe-ops/references/starframe-checklist.md`
  - `skill-candidates/repo-b-wsl-hybrid-ops/SKILL.md`
  - `skill-candidates/repo-c-boundary-governance/SKILL.md`
  - `skill-candidates/repo-c-mass-index-ops/SKILL.md`
  - `skill-candidates/repo-c-policy-schema-gate/SKILL.md`
  - `skill-candidates/repo-c-ranking-contracts/SKILL.md`
  - `skill-candidates/repo-c-trace-ndjson-validate/SKILL.md`
  - `skill-candidates/repo-d-mass-index-ops/SKILL.md`
  - `skill-candidates/repo-d-mass-index-ops/references/presets.md`
  - `skill-candidates/repo-d-ui-guardrails/SKILL.md`
  - `skill-candidates/repo-d-ui-guardrails/references/guardrails.md`
  - `skill-candidates/docs-alignment-lock/SKILL.md`
- Updated `references/recommended-skill-portfolio.md` with consolidated runtime core/advanced sets and governance lanes.
- Tightened cross-skill boundaries for repo mass-index and governance lanes to reduce deterministic overlap and dependency cycles reported by local audit tooling.
- Documented VS Code/Codex built-in compatibility and overlay reset recovery workflow:
  - `references/vscode-skill-handling.md`
- Added complete installed-skill catalog and usage/chaining guide for the expanded skill set:
  - `references/skill-catalog.md`
  - `references/usage-chaining-multitasking.md`
- Added Microsoft Edge browser preference skill for deterministic Playwright Edge-channel execution:
  - `skill-candidates/playwright-edge-preference/SKILL.md`
  - `skill-candidates/playwright-edge-preference/agents/openai.yaml`
  - `skill-candidates/playwright-edge-preference/references/edge-commands.md`
- Aligned policy and contribution docs to require catalog/guide synchronization and additive (non-conflicting) VS Code skill handling:
  - `AGENTS.md`
  - `README.md`
  - `CONTRIBUTING.md`
  - `SKILL.md`
  - `.github/pull_request_template.md`
  - `references/default-skill-system.md`
- Tightened repo-b bridge/comfy boundary wording to preserve capability while reducing deterministic dependency-loop noise in skill graph audits.
- Leveled up core governance skills with stronger deterministic contracts and progression controls:
  - `skill-candidates/skill-hub/SKILL.md`
  - `skill-candidates/usage-watcher/SKILL.md`
  - `skill-candidates/skill-cost-credit-governor/SKILL.md`
  - `skill-candidates/skill-cold-start-warm-path-optimizer/SKILL.md`
  - `skill-candidates/skill-installer-plus/SKILL.md`
  - `skill-candidates/code-gap-sweeping/SKILL.md`
  - `skill-candidates/request-loopback-resume/SKILL.md`
- Added explicit skill progression rubric and maturity tracking:
  - `references/skill-progression.md`

## [0.2.15] - 2026-02-19

### Changed

- Added 2 new Repo B candidates for AvatarCore and STARFRAME runtime changes:
  - `skill-candidates/repo-b-avatarcore-ops/SKILL.md`
  - `skill-candidates/repo-b-starframe-ops/SKILL.md`
- Upgraded `skill-candidates/repo-a-coordinator-smoke/` to include coordinator health/readiness probes in smoke expectations.
- Upgraded `skill-candidates/repo-b-control-center-ops/` to include control-center window manager and Electron launch checks.
- Expanded `skill-candidates/repo-c-shim-contract-checks/` contract coverage for audio/rag fail-closed behavior and replaced `rg`-based local contract scans.
- Updated `references/recommended-skill-portfolio.md` with the two new Repo B skill entries.

## [0.2.14] - 2026-02-14

### Changed

- Enforced usage-saving evaluation as a mandatory chain gate across policy docs:
  - `AGENTS.md`
  - `README.md`
  - `CONTRIBUTING.md`
  - `SKILL.md`
  - `.github/pull_request_template.md`
- Updated default chain order to explicitly require:
  - `usage-watcher` (mode + usage artifacts),
  - `skill-cost-credit-governor` (spend/chatter policy),
  - `skill-cold-start-warm-path-optimizer` (prewarm decision),
  before downstream mutation/consolidation lanes.
- Upgraded candidate skill workflows to fail closed when usage guardrail evidence is missing:
  - `skill-candidates/usage-watcher/SKILL.md`
  - `skill-candidates/skill-cost-credit-governor/SKILL.md`
  - `skill-candidates/skill-cold-start-warm-path-optimizer/SKILL.md`
  - `skill-candidates/skill-common-sense-engineering/SKILL.md`
  - `skill-candidates/skill-installer-plus/SKILL.md`
  - `skill-candidates/skills-discovery-curation/SKILL.md`
  - `skill-candidates/skills-consolidation-architect/SKILL.md`
- Updated `scripts/skill_game.py` default required chain so usage-saving skills are enforced in workflow scoring by default.

## [0.2.13] - 2026-02-12

### Changed

- Upgraded `skill-candidates/code-gap-sweeping/scripts/code_gap_sweep.py` with working-tree-aware diff support:
  - added `--diff-mode` (`committed`, `working-tree`, `combined`; default `combined`) so sweeps can include unstaged and untracked changes.
  - included untracked file detection in changed-file and TODO/FIXME scans.
  - added backward-compatible default `diff_mode` parameters for direct function callers.
- Tightened TODO/FIXME detection to marker-style additions and added deterministic dedupe/sort on emitted evidence.
- Expanded deterministic tests in `tests/test_code_gap_sweep.py` to cover:
  - release-hygiene checks with explicit diff mode.
  - working-tree mode file selection (including untracked files).
  - combined patch + untracked TODO/FIXME evidence behavior.
- Updated package version to `0.2.13` for release-hygiene lockstep on this script upgrade.

## [0.2.12] - 2026-02-12

### Changed

- Added deterministic unit coverage for newly introduced candidate-skill scripts that were previously flagged as untested:
  - `tests/test_code_gap_sweep.py` for `skill-candidates/code-gap-sweeping/scripts/code_gap_sweep.py`
  - `tests/test_workstream_resume.py` for `skill-candidates/request-loopback-resume/scripts/workstream_resume.py`
  - `tests/test_comfy_media_pipeline_check.py` for `skill-candidates/repo-b-comfy-amuse-capcut-pipeline/scripts/comfy_media_pipeline_check.py`
- Updated package version to `0.2.12` for release-hygiene lockstep on Python test additions.

## [0.2.11] - 2026-02-11

### Changed

- Added new candidate skill `skill-candidates/code-gap-sweeping/`:
  - `scripts/code_gap_sweep.py` for deterministic cross-repo gap scans (`tests_missing`, `docs_lockstep_missing`, `todo_fixme_added`, `release_hygiene_missing`).
  - `scripts/repo_family_pipeline.py` for deterministic full-pipeline command matrices across repo families (`repo_a`/`repo_b`/`repo_c`/`repo_d`) with checkpoint, sweep, and admission command lanes.
  - `references/gap-rubric.md` for severity mapping and remediation lanes.
  - `references/repo-family-pipeline.md` for all-repo pipeline matrix usage and family skill-pack mapping.
  - `agents/openai.yaml` metadata for direct invocation.
- Updated workflow docs to include `code-gap-sweeping` in the multi-repo baseline chain:
  - `AGENTS.md`
  - `README.md`
  - `CONTRIBUTING.md`
  - `SKILL.md`
  - `.github/pull_request_template.md`
  - `references/recommended-skill-portfolio.md`
- Validated cross-repo sweep execution with machine-readable output (`/tmp/code-gap-sweep-all.json`) and generated admission evidence for `code-gap-sweeping` via:
  - `scripts/arbitrate_skills.py ... --personal-lockdown --json-out /tmp/code-gap-sweeping-arbiter.json`
  - `skill-candidates/skill-installer-plus/scripts/skill_installer_plus.py plan/admit ... --json-out ...`
- Validated full repo-family pipeline matrix generation with machine-readable output and runnable command script:
  - `/tmp/repo-family-pipeline.json`
  - `/tmp/repo-family-pipeline.sh`
- Revalidated upgraded `code-gap-sweeping` admission/evidence after matrix additions:
  - arbiter pass (`/tmp/code-gap-sweeping-arbiter-v2.json`)
  - installer evidence (`/tmp/code-gap-sweeping-installer-plan-v2.json`, `/tmp/code-gap-sweeping-installer-admit-v2.json`)
  - classification surrogate (`/tmp/code-gap-sweeping-classification-v2.json`)
- Upgraded `skill-candidates/repo-b-mcp-comfy-bridge/` to align with current media pipeline surfaces:
  - added workflow/pipeline tool contract guidance for `shim.comfy.workflow.submit` and `shim.comfy.pipeline.run`,
  - added AMUSE and CapCut contract checks (`/api/amuse/*`, profile-level `capcut_export` metadata),
  - refreshed checklist and agent prompt metadata.
- Added new candidate skill `skill-candidates/repo-b-comfy-amuse-capcut-pipeline/`:
  - `scripts/comfy_media_pipeline_check.py` for deterministic preflight checks across MCP, Comfy pipeline profiles, AMUSE status, and CapCut export contract expectations.
  - `references/pipeline-contract.md` for failure modes and required profile contracts.
- Added new candidate skill `skill-candidates/request-loopback-resume/`:
  - `scripts/workstream_resume.py` for deterministic checkpoint/resume state management (`init`, `set`, `validate`, `resume`) across interrupted and multi-lane requests.
  - `references/state-contract.md` for lane status model, invariants, and resume action contract.
- Validated `request-loopback-resume` with deterministic evidence:
  - state validation/resume outputs (`/tmp/request-loopback-resume-validate.json`, `/tmp/request-loopback-resume-resume.json`)
  - arbiter admission (`/tmp/request-loopback-resume-arbiter.json`)
  - installer plan/admit evidence (`/tmp/request-loopback-resume-installer-plan.json`, `/tmp/request-loopback-resume-installer-admit.json`)
  - classification surrogate (`/tmp/request-loopback-resume-classification.json`)
- Updated workflow docs/templates to include `request-loopback-resume` in the default pipeline for interrupted work:
  - `AGENTS.md`
  - `README.md`
  - `CONTRIBUTING.md`
  - `SKILL.md`
  - `.github/pull_request_template.md`
  - `references/recommended-skill-portfolio.md`

## [0.2.10] - 2026-02-10

### Changed

- Added new candidate skill `skill-candidates/skill-installer-plus/`:
  - `scripts/skill_installer_plus.py` for local-first install planning, lockdown admission orchestration, and feedback-driven recommendation learning.
  - `references/learning-loop.md` for scoring inputs and operating cycle.
  - `agents/openai.yaml` metadata for direct invocation.
- Updated workflow system docs and templates to include `skill-installer-plus` explicitly:
  - `AGENTS.md`
  - `README.md`
  - `CONTRIBUTING.md`
  - `SKILL.md`
  - `.github/pull_request_template.md`
  - `references/recommended-skill-portfolio.md`
- Updated `scripts/skill_game.py` default required-skill chain to include `skill-installer-plus` so XP scoring reinforces installer-lane usage.
- Added missing `## Loopback` sections to:
  - `skill-candidates/repo-b-control-center-ops/SKILL.md`
  - `skill-candidates/repo-b-local-comfy-orchestrator/SKILL.md`
  - `skill-candidates/repo-b-mcp-comfy-bridge/SKILL.md`
  - `skill-candidates/repo-b-thin-waist-routing/SKILL.md`
- Ran consolidation upgrades for mass-index wrappers and tightened boundaries:
  - `skill-candidates/repo-b-mass-index-ops/SKILL.md`
  - `skill-candidates/repo-c-mass-index-ops/SKILL.md`
  - `skill-candidates/repo-d-mass-index-ops/SKILL.md`
  - overlap audit result improved from `merge_count=3` to `merge_count=0` for candidate skills at threshold `0.28`.

## [0.2.9] - 2026-02-10

### Changed

- Upgraded `scripts/arbitrate_skills.py` to use baseline-normalized churn scoring:
  - added `--baseline-window` sampling before each skill install,
  - evaluates removal on delta samples (`raw - baseline_max`) instead of absolute host process count,
  - emits both normalized and raw sampling fields in JSON evidence for forensics.
- Added `scripts/skill_game.py` to make workflow compliance game-like with deterministic scoring:
  - persistent local XP/level/streak ledger,
  - scoring for required gate usage (`skill-hub`, `skill-common-sense-engineering`, `skill-auditor`, `skill-enforcer`, `skill-arbiter-lockdown-admission`),
  - arbiter/auditor/enforcer evidence bonuses and penalties.
- Synchronized workflow docs and templates for the game loop and new baseline option:
  - `AGENTS.md`
  - `README.md`
  - `CONTRIBUTING.md`
  - `SKILL.md`
  - `.github/pull_request_template.md`
  - `references/recommended-skill-portfolio.md`

## [0.2.8] - 2026-02-10

### Changed

- Upgraded `skill-candidates/skill-auditor/scripts/skill_audit.py` to enforce mandatory skill-governance checks:
  - optional `--arbiter-report` ingestion with `--require-arbiter-evidence` fail-closed behavior.
  - explicit per-skill classification output (`unique` vs `upgrade`) with nearest-peer overlap score.
  - deterministic focused mode via `--only-include-skill` for targeted audits.
- Upgraded `skill-candidates/skill-hub/scripts/skill_hub_route.py` and related docs to require:
  - arbiter pass evidence for new/updated skills,
  - `skill-auditor` classification capture (`unique` vs `upgrade`),
  - loopback reroutes when classification/boundary decisions are unresolved.
- Updated governance candidate skill docs and references to align with mandatory gates:
  - `skill-candidates/skill-hub/`
  - `skill-candidates/skill-auditor/`
  - `skill-candidates/skill-enforcer/`
  - `skill-candidates/skills-discovery-curation/`
  - `skill-candidates/skills-cross-repo-radar/`
  - `skill-candidates/skills-consolidation-architect/`
- Synchronized policy docs (`AGENTS.md`, `README.md`, `CONTRIBUTING.md`, `SKILL.md`, `.github/pull_request_template.md`, `references/recommended-skill-portfolio.md`) so skill-change workflow now explicitly requires:
  - arbiter pass verification,
  - unique-vs-upgrade classification,
  - consolidation-first handling for upgrade classifications.

## [0.2.7] - 2026-02-10

### Changed

- Consolidated repo-b Comfy/MCP skill boundaries:
  - `skill-candidates/repo-b-mcp-comfy-bridge/` is now the canonical lane for MCP adapter + `shim.comfy.*` diagnostics, with explicit fail-closed checks.
  - `skill-candidates/repo-b-local-comfy-orchestrator/` now acts as a legacy compatibility wrapper that routes new work to `repo-b-mcp-comfy-bridge`.
- Tightened scope in `skill-candidates/repo-b-local-bridge-orchestrator/` to explicit `/api/agent` orchestration and guidance-hint validation, excluding MCP/Comfy diagnostics.
- Added new candidate skill `skill-candidates/skills-cross-repo-radar/`:
  - `scripts/repo_change_radar.py` for recurring multi-repo MX3/shim signal scans.
  - `references/radar-playbook.md` for cadence and triage thresholds.
- Added new candidate skill `skill-candidates/skill-common-sense-engineering/`:
  - practical human common-sense sanity checks for right-sized changes and obvious hygiene misses.
  - `references/common-sense-checklist.md`.
- Added new candidate skill `skill-candidates/skill-auditor/`:
  - `scripts/skill_audit.py` for deterministic audits of recently changed/new skills.
  - `references/audit-rubric.md`.
- Added new candidate skill `skill-candidates/skill-enforcer/`:
  - `scripts/skill_enforce.py` for cross-repo required-skill reference enforcement.
  - `references/enforcement-policy.md`.
- Added new candidate skill `skill-candidates/skill-hub/`:
  - `scripts/skill_hub_route.py` for baseline-first skill-chain routing.
  - `references/routing-matrix.md`.
- Upgraded `skill-candidates/skill-arbiter-lockdown-admission/` to include:
  - pre-admission artifact hygiene scanning and cleanup in workflow/checklist text.
  - new `scripts/artifact_hygiene_scan.py` for deterministic detection/removal of generated artifacts.
  - explicit maintenance trigger to update the skill when new recurring artifact patterns are observed.
- Upgraded `skill-candidates/skills-discovery-curation/` to include recurring multi-repo curation flow using `skills-cross-repo-radar` and baseline system-chain routing via `skill-hub`.
- Upgraded `skill-candidates/skill-hub/` to support loopback-capable routing and natural multitask decomposition:
  - baseline chain + parallel workstreams + merge chain output.
  - explicit loopback triggers/stop conditions via `references/loopback-protocol.md`.
  - auto-inclusion guidance for `multitask-orchestrator` when independent lanes are present.
- Ran `skill-auditor` against recent skill additions and resolved flagged workflow-structure gaps in mass-index skill wrappers/core.
- Updated discovery/admission documentation in `README.md`, `SKILL.md`, and `references/recommended-skill-portfolio.md` to reflect canonical vs legacy repo-b Comfy routing and the new always-on governance system (`skill-hub`, `skill-common-sense-engineering`, `skill-auditor`, `skill-enforcer`).
- Updated `skill-candidates/skill-trust-ledger/SKILL.md` examples to use `repo-b-mcp-comfy-bridge` evidence naming.

## [0.2.6] - 2026-02-09

### Added

- New candidate skill `skill-candidates/skill-cost-credit-governor/`:
  - `scripts/skill_cost_governor.py` for spend/risk analysis and `warn|throttle|disable` policy output.
  - `references/governor-workflow.md`
  - `references/policy-contract.md`
- New candidate skill `skill-candidates/skill-dependency-fan-out-inspector/`:
  - `scripts/dependency_inspector.py` for dependency graph, cycle detection, fan-out hotspots, and N+1 risk reporting.
  - `references/inspection-workflow.md`
  - `references/graph-contract.md`
- New candidate skill `skill-candidates/skill-cold-start-warm-path-optimizer/`:
  - `scripts/warm_path_optimizer.py` for cold-vs-warm analysis and prewarm planning.
  - `references/optimizer-workflow.md`
  - `references/latency-contract.md`
- New candidate skill `skill-candidates/skill-blast-radius-simulator/`:
  - `scripts/blast_radius_sim.py` for pre-admission risk scoring and acknowledgement gating.
  - `references/simulation-workflow.md`
  - `references/risk-heuristics.md`
- New candidate skill `skill-candidates/skill-trust-ledger/`:
  - `scripts/trust_ledger.py` for event recording, arbiter ingest, and trust-tier reports.
  - `references/ledger-workflow.md`
  - `references/scoring-contract.md`

### Changed

- Updated `README.md`, `SKILL.md`, and `references/recommended-skill-portfolio.md` to include discovery and admission guidance for the five new meta-governance skills.

## [0.2.5] - 2026-02-09

### Added

- New candidate skill `skill-candidates/repo-b-local-comfy-orchestrator/` for reliability-first local Comfy MCP resource orchestration in `<PRIVATE_REPO_B>`.
- New reference set for the skill:
  - `references/orchestrator-workflow.md`
  - `references/validation-contract.md`
  - `references/phase2-prompt-lifecycle-roadmap.md`
- New drop-in `<PRIVATE_REPO_B>` hook templates under `assets/repo_b/`:
  - `tools/local_comfy_orchestrator.py`
  - `tools/local_comfy_validate.py`
  - `tools/local_comfy_orchestrator.example.env`
  - `tests/tools/test_local_comfy_orchestrator.py`
  - `tests/tools/test_local_comfy_validate.py`

### Changed

- Updated `README.md`, `SKILL.md`, and `references/recommended-skill-portfolio.md` to include admission/discovery guidance for `repo-b-local-comfy-orchestrator`.

## [0.2.4] - 2026-02-09

### Added

- New candidate skill `skill-candidates/repo-b-local-bridge-orchestrator/` for credit-first local bridge orchestration in `<PRIVATE_REPO_B>`.
- New reference set for the skill:
  - `references/orchestrator-workflow.md`
  - `references/validation-contract.md`
  - `references/mx3-phase2-roadmap.md`
- New drop-in `<PRIVATE_REPO_B>` hook templates under `assets/repo_b/`:
  - `tools/local_bridge_orchestrator.py`
  - `tools/local_bridge_validate.py`
  - `tools/local_bridge_orchestrator.example.env`
  - `tests/tools/test_local_bridge_orchestrator.py`
  - `tests/tools/test_local_bridge_validate.py`

### Changed

- Updated `README.md`, `SKILL.md`, and `references/recommended-skill-portfolio.md` to include admission/discovery guidance for `repo-b-local-bridge-orchestrator`.

## [0.2.3] - 2026-02-09

### Added

- New candidate skill `skill-candidates/usage-watcher/` for usage burn-rate analysis and budget/rate-limit guardrails:
  - `scripts/usage_guard.py` for usage history analysis and budget planning
  - `references/cost-control-playbook.md`
  - `references/usage-csv-template.csv`

### Changed

- Added `usage-watcher` export/admission references to `README.md`, `SKILL.md`, `references/publish-notes.md`, and `references/recommended-skill-portfolio.md`.

## [0.2.2] - 2026-02-09

### Added

- New core candidate skill `skill-candidates/safe-mass-index-core/` with deterministic metadata-only indexing scripts:
  - `scripts/index_build.py` (bounded incremental/full build with budgets and optional sharded storage)
  - `scripts/index_query.py` (local artifact query by path/ext/lang/size/freshness/scope)
- New wrapper candidate skills that delegate to `safe-mass-index-core` presets:
  - `skill-candidates/repo-b-mass-index-ops/`
  - `skill-candidates/repo-d-mass-index-ops/`
  - `skill-candidates/repo-c-mass-index-ops/` (default sharded profile for very large repos)
- Index schema reference doc: `skill-candidates/safe-mass-index-core/references/index-schema.md`.

### Changed

- README candidate skill catalog now includes the new mass-index skill family.
- `references/recommended-skill-portfolio.md` now includes a large-repo mass-index recommendation and lockdown admission template for the new skills.
- `SKILL.md`, `CONTRIBUTING.md`, `.github/pull_request_template.md`, and `references/publish-notes.md` now include export-readiness guidance for skill-arbiter evidence reporting on new/updated skills.

## [0.2.1] - 2026-02-09

### Added

- Repository policy source file `AGENTS.md` with consolidated operational, release, and privacy rules.
- Hard privacy gate script `scripts/check_private_data_policy.py` to block private repo identifiers and user-specific absolute paths.
- Local hook bootstrap `scripts/install_local_hooks.sh` plus tracked pre-commit hook at `.githooks/pre-commit`.
- New candidate skill `skill-candidates/docs-alignment-lock/` for docs-policy alignment and pre-PR privacy/release checks.

### Changed

- CI now enforces `python3 scripts/check_private_data_policy.py` and compiles the new checker script.
- PR template validation now includes privacy policy and docs-alignment checks.
- Documentation set (`README.md`, `CONTRIBUTING.md`, `SKILL.md`) now documents the privacy lock workflow.
- Candidate skill docs were sanitized to placeholder-based repo/path references instead of private identifiers.
- Candidate skill folder/name surfaces were redacted to neutral `repo-a`/`repo-b`/`repo-c`/`repo-d` naming.
- Added a standard skill progress declaration format:
  - `New Skill Unlocked: <SkillName>`
  - `<SkillName> Leveled up to <LevelNumber>`

## [0.2.0] - 2026-02-09

### Added

- Support for local whitelist and immutable skill files:
  - `--whitelist` (`.whitelist.local` by default)
  - `--immutable` (`.immutable.local` by default)
- Support for promoting passing skills with `--promote-safe`.
- Personal lock-down mode via `--personal-lockdown`:
  - requires local `--source-dir`
  - auto-promotes passing skills to whitelist + immutable
  - rejects symlinked control files and symlinked local skill paths
- Validation for skill names and list filename arguments.
- Optional local source install flow via `--source-dir` in the CLI contract docs.
- Release automation helpers:
  - `scripts/prepare_release.py` for version bump + changelog entry scaffolding.
  - `scripts/check_release_hygiene.py` for PR release-gate validation.
- Repository metadata files for dependency and build declarations (`requirements.txt`, richer `pyproject.toml` fields).

### Changed

- `--max-rg` is now constrained to `1-3` with `3` as the hard maximum safety rail.
- Blacklisting behavior is permanent within this tool's policy:
  blacklisted skills are denied and deleted if present.
- Third-party repo-based candidates are deny-by-default unless explicitly promoted.
- CI now enforces release hygiene on pull requests for release-impacting changes.
- Documentation and PR template now include a standard release-before-PR workflow.

## [0.1.0] - 2026-02-09

### Added

- Initial public release of `skill-arbiter`.
- Core arbitration loop:
  install candidate skill, sample `rg.exe` process churn, remove noisy skills, and persist blacklist decisions.
