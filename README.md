# skill-arbiter

[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE.txt)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Platform: Windows-focused](https://img.shields.io/badge/platform-Windows--focused-informational)

`skill-arbiter` is a Windows-first NullClaw host security app for local skill governance, curated-source discovery, guarded threat suppression, and self-governance.

It started as an `rg.exe` churn moderator. It now acts as a capability firewall for local agent skills and related automation surfaces.

Local skill governance and threat suppression console with guarded operator actions, source legitimacy tracking, and operator-confirmed remediation.

### Live PC Control stack health
When STARFRAME_STACK_HEALTH_URL is unset, the local agent reads the loopback PC Control stack-health route at http://127.0.0.1:8890/v1/agent-fabric/stack/health. The operator UI reports the current service summary and per-service probe state. Set the variable to an explicit empty value to disable this optional integration; no model, token, or remediation command is imported.


## Shared Governance Baseline

Shared-host readiness is capability-scoped: an admitted LAN application does not
require every local model feeder, WinRM, RDP, or a display marker. The Cybertron
host helper records actual probe hosts, keeps internal controls local, and checks
required HTTP health without changing service/network settings. See the
[host readiness contract](skill-candidates/cybertron-fabric-host-ops/references/host-readiness.md).
Storage and compute skills preserve their full workflows while deriving machine
roles from the active profile. This does not broaden public export, credential,
installation, or agent mutation authority in the other governance documents.

This repo stays aligned to the public-safe governance baseline in
`BOUNDARIES.md`, `docs/PROJECT_SCOPE.md`, `docs/SCOPE_TRACKER.md`, and the
generated alignment references shipped in `references/`.

## Private recursive quest chain

Successful internal and external lanes are expected to recurse back into the
private stack through one safe template:

`work internal -> work external -> validate -> update config/rules -> trickle back into private stack -> ledger -> repeat`

Operationally, that template resolves to:

`candidate -> validate -> promote -> ledger`

Use it as the binding private-first SOP for broader stack propagation:

- internal repo work and private governance updates land first
- external or third-party lessons remain candidates until validated against
  live repo evidence, checks, and current ledger truth
- approved lessons then update repo-owned rules, config surfaces, prompts, or
  governance docs in the owning private repo
- the promotion is recorded in ledger or quest evidence so it becomes
  institutional memory instead of transcript drift

Daily Pulse is an internal signal input for candidate generation and
prioritization only. Pulse does not outrank live repo evidence, validation
results, or current ledger truth.

Personal-life and employment context is non-authoritative for repo work. If a
Pulse item, continuity artifact, or external lane would pull that context into
repo-owned docs, prompts, governance notes, or export lanes, fail closed and
leave it out.

Desktop-scoped consulting projects stay local and are not auto-promoted into
repos, governance docs, prompt surfaces, or public export lanes unless Eddie
explicitly opens a scoped private lane for that work.

## The skill game

Skills are not just admitted or denied — they play a progression game:

`skill chaining -> quest goals -> EXP -> level ups -> bonus XP`

- **Skill chaining.** Skills run in priority order through the chain contract
  (`skill-hub` first; ambiguous chains fail closed back to `skill-hub`).
  The admitted set is the chainable pool the skill router draws from (skill routing: prompt → skills; see [references/shared-vocabulary-glossary.md](references/shared-vocabulary-glossary.md)).
- **Quest goals.** Chains complete governed quests. Skills earn quest XP when
  they help complete a quest (+10 per checkpoint, +5 per step); completion
  also grants cumulative agent XP.
- **EXP.** Quest XP accrues per skill; agent XP accrues per agent across quests.
- **Level ups.** Skills level 1-8+ on a fixed rubric: functional baseline,
  explicit boundary + fail-closed, reproducible evidence contract, multi-mode
  operation, integrated into the default chain, stable policy anchor,
  cross-repo or operator-critical hub. Level-up evidence: passing
  privacy/public-shape gate, passing self-governance scan, updated tests,
  docs in lockstep, updated generated references.
- **Bonus XP.** New-skill discovery (+60), config level-up (+125), and an
  OVER-SKILL chain-length multiplier (chains over 10 skills: 2.0x base,
  +0.1 per skill).

Agents rank on cumulative XP and streak quality: `baseline -> functional ->
multi_lane -> system_anchor -> operator_critical -> legendary`. A high-level
agent is the aggregate result of repeated successful multi-skill quests, not
a handcrafted badge.

The arena rules are player-agnostic: a new participant entering the arena
(OpenClaw or otherwise) plays by the same rules — same chains, same XP,
same rubric. No special-casing, no rule changes for new players.

New or materially improved skills declare it in the open:

```text
New Skill Unlocked: <SkillName>
<SkillName> Leveled up to <LevelNumber>
```

### Master execution loop

Every task runs one loop:

`receive task -> plan -> set goal (short/long) -> entry skill -> chain -> fail closed / complete -> recheck -> repeat`

- **Receive task.** Intake first — no work before the task is named.
- **Plan.** The plan before the chain.
- **Set goal.** Short or long — the quest goal the chain serves.
- **Entry skill.** The skill router picks the baseline chain's entry point.
- **Chain.** Execute through the priority chain.
- **Fail closed / complete.** The only two terminal states. Ambiguity fails
  closed to `skill-hub`.
- **Recheck.** Verify the terminal state against the completion criteria,
  then repeat.

Every quest chain in `references/skill-priority-chain-contract.json`
instantiates this loop.

### Quest completion

A quest completes when a **full plugin progression** earns an **acceptable
critic pass**: the plugin's skill chain runs to a terminal state
(`complete`, not fail-closed), and the critic — the recheck stage —
verifies it against the chain's completion criteria. Fail-closed is a valid
terminal state for the loop, but it is not a completion; it skill-routes back
to retry, not to XP. Rewards also require persisted adjudicated execution
receipts and successful governance. Declared skill names remain claims;
only verified observed skills feed rewards and per-skill analytics. A
compliant technical failure earns zero XP; governance violations retain
their consequence-based penalties.

### Worked example

Eddie asks for a blender edit:

`request -> Codex plans -> calls plugins -> completes/fails -> tries other
methods / resolves -> critic check -> check pass -> visual acceptance from
user and screenshot -> quest complete`

The user acceptance and screenshot are the final gate: the critic verifies
against criteria, but the quest completes on Eddie's visual sign-off with
the evidence captured.

Live level table: `references/skill-progression.md`. Quest contract and bonus
rules: `docs/reports/skill-quest-audit-2026-04-08.md`,
`skill_arbiter/quest_runtime.py`.

## Release lane

`skill-arbiter` uses a private-first release workflow.
- private-only code and tests may exist in the private authoring lane
- public releases are reviewed exports, not direct edits to public `main`
- public branch pushes, public PRs, public mirror pushes, and public bot-review triggers require Eddie's explicit approval for that exact public action
- this machine's local `skill-arbiter` install must load from the private authoring repo, not the downstream public mirror
- public-bound changes must pass the privacy, security, and release gates before merge
- GitHub checks and Codex review are required before any public merge
- private surfaces never export (including `skill_arbiter/private/` and `tests/private/`)
- personal-life, employment, and desktop-local consulting context never export by default
- `python scripts/export_public_mirror.py --audit-only` performs the read-only, redacted tracked-plus-untracked mirror audit before any separately approved export action

Use [`docs/PUBLIC_EXPORT_WORKFLOW.md`](docs/PUBLIC_EXPORT_WORKFLOW.md) for the
binding private-first export contract and [`public/README.md`](public/README.md)
for the repo-local export staging area.

## Discovery index

Use [`skill-catalog.md`](skill-catalog.md) as the canonical repo-owned skill
index for humans, mirrors, and crawlers. The generated
[`references/skill-catalog.md`](references/skill-catalog.md) remains the deeper
inventory and governance view.

## Skill candidate index

The repo treats `skill-candidates/` as a first-class overlay discovery surface.
Notable repo-backed candidate workstreams include:

- `skill-candidates/codex-config-self-maintenance/` for safe Codex config.toml
  maintenance, candidate-first validation, and machine-target profile
  propagation
- `skill-candidates/white-hat/` plus `skill-candidates/skill-hub/` for
  defender-first third-party contribution quests that check open PR overlap,
  keep ledger evidence live, and prefer maintainer-first remediation
- `skill-candidates/` overall for overlay skills that are audited before admit

## App preview

Public-safe preview capture from an isolated browser session:

![Skill Arbiter Security Console preview](docs/images/skill-arbiter-security-console-public-preview.png)

## Reality check

- The desktop app is useful on its own for local inventory, baseline reconciliation, attribution, and guarded mitigation.
- Collaboration and learning views get stronger when the app is used alongside real local coding-agent work.
- The public README stays product-facing; detailed maintainer doctrine and workstation-specific routing rules live in `AGENTS.md` and `BOUNDARIES.md`.
- Treat the app as a governance console with operator-confirmed actions, not as a shortcut around review for destructive or security-sensitive decisions.

## AI warning

- Codex, GitHub Copilot, and other AI/agent systems can make mistakes.
- This app can surface useful governance and risk signals, but it does not turn AI output into ground truth.
- Operator review is still required before trusting destructive actions, provenance claims, upgrade advice, or security conclusions.
- If the app, agent, or upstream AI workflow disagrees with observed reality, treat that as a bug or mismatch to investigate, not proof that the machine is right.

## For humans

1. Install the Python requirements and desktop-shell dependencies.
2. Launch the desktop app through the accepted shell-free Windows launcher.
3. Run the public and privacy gates before treating the repo as publish-ready.
4. Use the app as a local governance console, not as a shortcut around operator review.

## For AI agents

- Read `AGENTS.md`, `BOUNDARIES.md`, and this README before acting on publish or runtime claims.
- Keep the repo loopback-local and treat the desktop shell plus local agent as the public product surface.
- Run `python scripts/check_private_data_policy.py` and `python scripts/check_public_release.py` before reporting public readiness.
- When active code, configuration, tests, docs, skills, or generated surfaces disagree, bind the newest explicit operator instruction first and run `paradox-conflict-resolver`; stale contradictory state is a blocker, not a fallback.
- Do not describe the repo as a generic browser-tool or headless-first security app when the accepted path is the shell-free local desktop.

## What it does

- Inventories installed skills under `$CODEX_HOME/skills`
- Reconciles built-in VS Code/Codex skills against the official `openai/skills` baseline
- Tracks `.system` skills, overlay candidates, curated third-party sources, and recent-work-relevant skills
- Scores high-risk patterns:
  - typosquats and fake installers
  - npm/npx/postinstall persistence
  - stale and untracked Python
  - vendored `python.exe` / `pythonw.exe`
  - hidden process launch
  - browser auto-launch abuse
  - credential prompt theft patterns
  - broad process-kill logic
  - tool/resource fan-out with remote execution surfaces
- Applies guarded local response:
  - admit
  - quarantine
  - disable
  - operator-confirmed delete / kill
- Audits itself with the same policy engine so the app does not become part of the problem
- Records operator-visible workflow outcomes and repeatable remediation patterns from real agent work
- Composes admitted skills into governed capability-pack candidates with explicit role, tool, context, approval, and lease boundaries
- Evaluates capability-pack composition risk, issues task-scoped execution authority, and adjudicates direct runtime receipts
- Detects paradoxical, mutually exclusive, self-negating, and stale semantic conflicts across active governance surfaces, isolates the conflict core, and rejects superseded state before normal implementation continues
- Publishes a distinct core-app evidence panel and per-user startup/refresh checkpoint for the Skill Arbiter console
- Reads exact allowlisted loopback sources to show the latest successful LM Studio Qwen handoff and MX3 last-work receipt without copying raw model output
- Keeps MX3 named multiple-input capability proof separate from hardware-execution proof so source validation is never promoted into a false live-runtime claim

## Runtime model

- Desktop shell: embedded local UI via `pywebview`
- Agent: loopback-only Python server on `127.0.0.1:17665`
- WSL compatibility: Codex lanes can verify or start the same private loopback
  agent with the repo-owned `scripts/ensure_nullclaw_agent.py` helper.
- Native detached startup is lease-backed rather than fire-and-forget. The
  helper records the owning task/session, PID and creation time, executable and
  launch fingerprints, repo script identity, and endpoint under the ignored
  desktop runtime directory. A later invocation adopts only an exact process
  match; PID reuse, executable drift, command drift, or a malformed lease fails
  closed. Startup timeout cleans only that verified owned tree, waits for exit,
  verifies the loopback listener is gone, and writes an operator-auditable
  receipt. It never uses process-name-wide or port-only destructive cleanup.
- Default policy mode: `guarded_auto`
- UI model: layered operator workflow with critical-first triage
- Core-app evidence refresh: attached to the existing bounded health refresh path; it does not create another timer, load a model, or restart a source runtime
- Startup flow:
  1. app open
  2. agent attach/start
  3. self-checks
  4. inventory refresh
  5. operator actions enabled
- Desktop launch acceptance is strict:
  - no empty `cmd.exe`, `powershell.exe`, or `pwsh.exe` windows may flash or remain open during startup
  - public desktop launch surfaces must stay shell-free; PowerShell or `cmd` wrappers are developer helpers only
- No external browser launch in the normal operator path
- Capability-pack preview remains an inspection surface. Authorized work uses
  the issued task-scoped lease through PC Control or the owning runtime, and
  direct execution receipts flow back into Skill Arbiter for adjudication and
  progression.

## Local advisor

The app uses a dedicated local coding-security advisor for short notes and live
runtime supervision.

Defaults:

- `NULLCLAW_AGENT_BASE_URL` defaults to the LM Studio OpenAI-compatible authority `http://127.0.0.1:1234/v1`
- `NULLCLAW_AGENT_MODEL` is operator-selected; if unset the app reports `selection_required` and never chooses from inventory
- `NULLCLAW_AGENT_ENABLE_LLM=1`

The advisor must remain loopback-local by default. Changing away from the canonical LM Studio OpenAI-compatible route requires an explicit `NULLCLAW_AGENT_BASE_URL`.

Compatibility contract:

- The advisor may use any loopback-hosted OpenAI-compatible coding-model surface.
- Supported local hosts include LM Studio, MemryX shim lanes, and other local model services exposing `/v1/models` and `/v1/chat/completions`.
- The runtime now probes multiple local loopback endpoints and follows the first live compatible lane instead of assuming one fixed model host forever.
- No remote advisor host is allowed by default.

Model policy:

- Fast local Qwen-compatible lanes are preferred for the default operator path.
- Operator overrides are allowed for narrow specialized tasks, but they must remain local, explicit, and visible in the app state.

Subagent delegation policy:

- Healthy local OpenClaw-compatible subagents are preferred for quick bounded work.
- Cloud sidecars are optional and not part of the default operator path.

## Quick start

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Install desktop shell dependencies (required for the managed security-console launcher):

```bash
cd apps/nullclaw-desktop
npm install
```

Open the desktop app for developer/debug work:

```bash
python scripts/nullclaw_desktop.py
```

The Python entrypoint is not the accepted public desktop launch surface because it can still inherit a visible shell host.

Open the desktop app through the accepted no-shell Windows launcher:

```powershell
wscript.exe //B //Nologo .\scripts\launch_security_console.vbs
```

Developer helper from an already-open shell:

```powershell
.\scripts\start_security_console.ps1
```

The managed launcher expects a repo-local Electron runtime under `apps/nullclaw-desktop/node_modules/electron`.
Do not treat the PowerShell helper as a public desktop startup path; the accepted no-flash launch surfaces are the VBS launcher and the installed shortcuts.

Install branded desktop and Start Menu shortcuts:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install_security_console_shortcut.ps1
```

The installed shortcuts use a silent `wscript` launcher so the console does not bounce through visible PowerShell or `cmd` wrappers, and startup acceptance is not met if an empty shell window flashes even briefly.

Install the persistent process-policy guard from an already-open administrator
or operator shell:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\Install-ProcessPolicyGuard.ps1
```

The installed `SkillArbiter-ProcessPolicyGuard` task does **not** retain that
installer shell.  Its logon action targets the resolved `pythonw.exe` directly,
uses a named single-instance mutex and cooperative stop event, and writes its
bounded status plus rotating lifecycle events to the private state root on the
same non-system drive as this repository.  A PowerShell, `pwsh`, `cmd`, WScript,
or console-host parent is a startup acceptance failure.

Stop the desktop app and loopback agent cleanly:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\stop_security_console.ps1
```

Run the agent headless:

```bash
python scripts/nullclaw_agent.py
```

Ensure the agent is running from WSL or another developer shell:

```bash
python scripts/ensure_nullclaw_agent.py --json
```

Use `--status-only --json` for a cheap readiness check that does not start
anything. In WSL, the helper starts the agent in a persistent tmux session named
`skill-arbiter-private-agent` when `/v1/ready` is not already green.

Summarize Windows/WSL carryover for skills, plugins, MCP tooling, and required
repo helpers:

```bash
python scripts/check_wsl_stack_parity.py --json
```

The full repair/audit implementation remains in the private control repo
specified by `STARFRAME_PC_CONTROL_ROOT` or `--pc-control-root`;
Skill Arbiter consumes that local evidence as the governance surface instead of
duplicating a divergent parity engine.

Refresh the machine-generated catalog:

```bash
python scripts/generate_skill_catalog.py
```

Run the privacy gate:

```bash
python scripts/check_private_data_policy.py
```

Refresh the machine-generated vetting report:

```bash
python scripts/generate_skill_vetting_report.py
```

Refresh the machine-generated SkillHub alignment artifacts:

```bash
python scripts/generate_skillhub_alignment.py
```

Run the secret hygiene gate:

```bash
python scripts/check_secret_hygiene.py
```

Run the external review hygiene gate:

```bash
python scripts/check_external_review_hygiene.py
```

Run the public-release gate:

```bash
python scripts/check_public_release.py
```

## GitHub Actions policy

This public repo is configured for a `local_only` GitHub Actions policy.

- CI and secret-scan workflows must remain self-contained and repo-local.
- Do not add marketplace or third-party `uses:` steps unless the repository
  policy changes first.
- Workflow startup should rely on shell steps plus in-repo Python checks so the
  public branch still validates under restricted Actions settings.

## Skill doc review policy

`skill-candidates/**/SKILL.md` and their adjacent references are treated as
behavior-governing surfaces.

- Review them like prompt-policy or orchestration code, not passive prose.
- Human review is required for changes to trigger language, scope boundaries,
  loopback/escalation/approval semantics, and examples that imply runtime or
  host assumptions.
- External contributor PRs should not add workflow hooks, vendor review
  integrations, or secret-bearing config changes unless explicitly requested by
  a maintainer.
- Repo-local automation enforces an external review hygiene gate over governed
  surfaces to catch vendor-review markers and non-local workflow actions before
  merge.

## Local API

The desktop UI talks to a local-only loopback API:

- `GET /v1/health`
- `GET /v1/quests/status`
- `POST /v1/quests/record`
- `GET /v1/about`
- `POST /v1/self-checks/run`
- `GET /v1/privacy/status`
- `POST /v1/inventory/refresh`
- `GET /v1/inventory/skills`
- `GET /v1/inventory/sources`
- `GET /v1/incidents`
- `GET /v1/mitigation/cases`
- `POST /v1/mitigation/plan`
- `POST /v1/mitigation/execute`
- `GET /v1/collaboration/status`
- `POST /v1/collaboration/record`
- `GET /v1/skill-game/status`
- `POST /v1/skill-game/record`
- `GET /v1/public-readiness`
- `POST /v1/public-readiness/run`
- `GET /v1/agent-runtime/status`
- `POST /v1/admission/evaluate`
- `GET /v1/capability-packs`
- `GET /v1/capability-packs/{pack_id}`
- `GET /v1/capability-packs/{pack_id}/effective-policy`
- `POST /v1/capability-packs/evaluate`
- `POST /v1/capability-packs/simulate`
- `POST /v1/capability-leases/preview`
- `POST /v1/capability-leases/issue`
- `POST /v1/capability-leases/adjudicate`
- `GET /v1/skill-usage/status`
- `POST /v1/skill-usage/record`
- `POST /v1/quarantine/apply`
- `POST /v1/actions/confirm`
- `GET /v1/audit-log`

Read-only `GET` endpoints remain usable for local CLI/status tools. Every
state-changing `POST` endpoint requires a per-user local bearer token via
`Authorization: Bearer <token>` or `X-Skill-Arbiter-Token`; the token is
provided to the sandboxed Electron renderer through the desktop main-process
bridge and is never stored in repo-tracked config. CORS is allowlist-only for
loopback origins, rejects `Origin: null`, and never emits wildcard origins.

## Inventory coverage

The live inventory pipeline covers:

- installed top-level skills
- installed `.system` skills
- overlay candidates under `skill-candidates/`
- official OpenAI upstream baseline from `openai/skills`
- local Codex config under `%USERPROFILE%\\.codex`
- Codex app, VS Code, and GitHub Copilot instruction surfaces across the local workspace
- curated third-party sources already tracked by the repo
- threat-matrix references for OpenClaw / NullClaw discovery surfaces
- recent-work relevance from cross-repo radar artifacts
- ownership and legitimacy scoring for official built-ins, repo-owned skills, candidates, and unowned local installs
- rejected third-party candidate stubs stay attributable in the repo references, but are kept out of the active live inventory until they are rebuilt or explicitly installed for review

What this does **not** mean:

- the desktop alone can infer meaningful collaboration history without Codex/Copilot-driven work
- the skill-game lane can stay present as part of the harness, but progression quality depends on real governed agent work being recorded
- the interop surfaces prove much on their own beyond presence-level tracking unless Codex/Copilot workflows are actually active

See:

- [references/shared-vocabulary-glossary.md](references/shared-vocabulary-glossary.md) — shared Skill Arbiter ↔ ASIM vocabulary (skill routing vs model routing, chain, ledger, admission, orchestration)
- [references/skill-catalog.md](references/skill-catalog.md)
- [references/skill-vetting-report.md](references/skill-vetting-report.md)
- [references/OPENCLAW_NULLCLAW_THREAT_MATRIX_2026-03-11.md](references/OPENCLAW_NULLCLAW_THREAT_MATRIX_2026-03-11.md)
- [references/vscode-skill-handling.md](references/vscode-skill-handling.md)
- [references/skillhub-alignment-matrix.md](references/skillhub-alignment-matrix.md)
- [references/skillhub-source-ledger.md](references/skillhub-source-ledger.md)

## Collaboration and skill learning

The console now records governed collaboration outcomes from real agent work and turns repeatable
patterns into actionable skill recommendations.

- These lanes are part of the harness in this app. Real Codex or GitHub Copilot-driven work improves their evidence quality; without that input, the app still opens and inventories locally but progression and recommendations become thinner.
- collaboration events are stored in local-only state
- trust-ledger and skill-game lanes receive the same outcome evidence
- the skill-game now reports the original long-lived skill levels from `references/skill-progression.md`
- those original levels are a longitudinal progress ledger for the real skill estate, not a deprecated legacy-only display
- the desktop app can recommend whether a pattern should become a new skill, an upgrade, or a consolidation
- `heterogeneous-stack-validation` is the governed candidate lane for mixed local-plus-remote validation work like the current stack sweep
- The desktop shows section-local refresh failures in place instead of leaving zero/default placeholders that can look like data loss

## Usage reduction and local compute evidence

The cost and routing skills now consume loopback stack accounting evidence rather
than reasoning only from manual credit logs or static budgets.

- `usage-watcher`
- `local-compute-usage`
- `skill-cost-credit-governor`

These skills can now ingest and compare:

- `TPK`
- `authoritative_cost`
- `displacement_value_preview`
- `benchmark_api_equivalent_cost`
- `local_marginal`
- `cloud_equivalent`
- `savings vs cloud`
- routing/provider provenance
- local runtime latency and lane health

The key contract is dual-ledger:

- `authoritative_cost` remains strict billing truth
- `displacement_value_preview` remains benchmarked non-billing shadow value

That distinction is now a governed input to usage reduction, local-first routing,
and skill upgrade recommendations instead of a manual after-the-fact story.

Empirical mode selection is also a governed input now.

Multi-GPU throughput guidance follows the same evidence rule. Repo-tracked
skills may require asymmetric split sweeps and strongest-device baselines, but
they must derive device order from live inventory or a private
`<HOST_PROFILE_ID>` rather than hard-coding one workstation's topology into
public-shape guidance.

See:

- [references/empirical-mode-routing-telemetry.md](references/empirical-mode-routing-telemetry.md)
- [references/usage-mode-session-template.json](references/usage-mode-session-template.json)

Use these when a real usage pattern shows that:

- greenfield app work behaves differently from maintenance,
- lower-cost sessions can still outperform high-burn sessions on steady progress,
- completion-adjusted progress is a better policy signal than raw spend alone.

The same telemetry also governs subagent placement:

- local OpenClaw-compatible subagents first
- `gpt-5.6-luna` cloud sidecars at high reasoning second; Luna low is forbidden
- premium model tiers preserved for the main lane unless the operator explicitly escalates
- Main expert threads preserve their assigned reasoning posture across usage reset, economy mode, and cost-control batching. The current `codex_gpt56_tier_policy.json` split keeps the Main Arbiter and critical owners on `gpt-5.6-sol` with `ultra`/max reasoning, standard repo experts on `gpt-5.6-terra` with high reasoning, and bounded workers on `gpt-5.6-luna` with high reasoning. Workers and subagents use lower-cost sidecar policy only in scoped support lanes; admitted local models remain the first route and new work stays within the governed GPT-5.6 fleet.
- The Main-Arbiter tier is a role contract, not proof that an arbiter task is live. When no validated instance exists, Eddie-authorized private work proceeds through the same deterministic privacy, test, export, and visible-acceptance gates without inventing a review receipt or allowing another task to change a recipient's model/reasoning posture.

After a Codex app, Plugin Directory, model-catalog, or MCP/tool-host update, run
`scripts/audit_live_codex_capability_surface.py`. It inventories nested local
skills, plugin-contributed namespaced skills, active config skill entries,
plugin cache/enablement, MCP command and cwd paths, duplicate entrypoints,
GPT-5.6 profile parity, managed-plugin overlay admission, and custom-tool-output
shape/authority risks. Enabled managed-plugin gaps are never cache-edited: bind
their exact source hashes to repo-owned overlays with
`scripts/validate_managed_plugin_overlays.py`, then whitelist and immutable-pin
the passing overlay through personal lockdown. See
[`references/live-codex-capability-surface-audit.md`](references/live-codex-capability-surface-audit.md).

When the live Codex app discovers an upstream skill that the strict core quick
validator rejects, do not strip source metadata. Use
`scripts/validate_skill_metadata_compatibility.py` with a named repo-owned
profile. The compatibility gate reads UTF-8, validates generated/template
identity, preserves source hashes, and treats hooks, host/trust declarations,
and other runtime-sensitive fields as data requiring a separate execution
admission. The admitted operator skill is
`starframe-upstream-skill-metadata-compatibility`.

For whole-plugin validation, run the official bundled plugin/skill validators
first, then reconcile only recognized current vendor-schema extensions with
`scripts/reconcile_plugin_validator_compatibility.py`. A known extension is a
schema-compatibility result, not runtime admission. Any unknown failure on an
enabled plugin remains blocking; plugin caches stay immutable upstream
evidence.

When a current `.system` skill and a local STARFRAME overlay expose the same raw
name, use `scripts/validate_local_skill_aliases.py` and
`starframe-local-skill-alias-governance`. The system entrypoint keeps the
canonical name; the complete local tree moves to a namespaced folder whose name
matches its frontmatter. Candidate exclusions/overrides must pass against the
full live inventory before apply, and the post-apply run must pass without
either. Unregistered or newly divergent duplicates fail closed; no skill is
deleted or disabled.

## Mitigation workflow

The desktop app treats findings as live mitigation cases, not static warnings.

Operator flow inside the desktop app:

1. startup flow and host/agent state
2. critical queue with critical and high findings pinned at the top
3. active finding explainer and runbook
4. mitigation actions
5. inventory, sources, and interop review
6. privacy, release, support, and audit evidence

Default response chain:

1. preserve evidence
2. quarantine fast
3. strip suspicious artifacts
4. report the case
5. request review if the skill looks legitimate
6. rebuild clean from a trusted source when possible
7. blacklist if hostile
8. remove or refactor
9. audit threat vectors
10. audit sources
11. evaluate adjacent vectors
12. document the outcome
13. repeat the scan

Case planning now separates:

- `official_trusted`
- `owned_trusted`
- `needs_review`
- `blocked_hostile`

so the console can legitimize the local stack without pretending every dangerous capability is malware.

## Public export rule

This private repo may carry private-only implementation surfaces, but anything
exported to the public mirror must remain public-shape only.

- Do not export usernames, personal names, absolute private paths, private repo names, raw host evidence, or secrets unless explicitly authorized for public release.
- Public-bound docs and JSON stay placeholder-safe before they leave this repo.
- Raw local evidence, audit events, destructive-action records, and private-only modules stay out of the public mirror.

## SkillHub alignment

`skill-arbiter` now treats SkillHub as a bounded discovery surface, not a
trusted install source by default.

- SkillHub metadata may be used for shortlist building and gap mapping.
- Candidate content must still be resolved back to GitHub and pass third-party intake plus lockdown admission before import.
- The current source posture is recorded in `references/skillhub-source-ledger.*`.
- SkillHub is only promotable above `discovery_only` after a clean bounded first wave.

## Public support

Public support and project links surfaced by the desktop app:

- GitHub repo: `https://github.com/grtninja/skill-arbiter`
- GitHub issues: `https://github.com/grtninja/skill-arbiter/issues`
- GitHub security: `https://github.com/grtninja/skill-arbiter/security`
- Patreon: `https://www.patreon.com/cw/grtninja`

The desktop UI copies these links to the clipboard instead of opening external browsers automatically.

See also:

- [SUPPORT.md](SUPPORT.md)
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)

## Public release readiness

Before publishing or widening distribution:

1. Run `python scripts/check_private_data_policy.py`.
2. Run `python scripts/check_public_release.py`.
3. Confirm the desktop app shows a passing Public Release panel.
4. Confirm icon assets and shortcut installers are present.
5. Confirm the intended public export set remains public-shape only.
6. Sync the approved subset into `public-mirror` and re-run the release/privacy gates there before any public push.

## Safety and abuse handling

`skill-arbiter` is a defensive local-host security console.

- It is for quarantine, review, and remediation of risky skills and automation surfaces.
- It is not for persistence abuse, credential theft, remote compromise, or stealth operator bypass.
- Destructive actions stay operator-mediated or clearly audited in local-only state.
- Public docs and artifacts stay sanitized so the repository does not become a leak surface.

## Validation

```bash
python scripts/arbitrate_skills.py --help
python scripts/nullclaw_agent.py --help
python scripts/ensure_nullclaw_agent.py --status-only --json
python scripts/check_wsl_stack_parity.py --json
python scripts/audit_live_codex_capability_surface.py --help
python scripts/audit_repo_skill_admission_parity.py --help
python scripts/validate_repo_skill_candidates.py --help
python scripts/reconcile_plugin_validator_compatibility.py --help
python scripts/validate_local_skill_aliases.py --help
python scripts/migrate_skill_frontmatter_metadata.py --help
python - <<'PY'
import json, urllib.request
for path in ["/v1/quests/status", "/v1/collaboration/status"]:
    with urllib.request.urlopen("http://127.0.0.1:17665" + path, timeout=5) as response:
        print(path, response.status, json.loads(response.read().decode()).get("host_id", ""))
PY
python scripts/generate_skill_catalog.py
python scripts/generate_skill_vetting_report.py
python scripts/generate_skillhub_alignment.py
python scripts/check_private_data_policy.py
python scripts/check_external_review_hygiene.py
python scripts/check_secret_hygiene.py
python scripts/check_public_release.py
python scripts/audit_village_tool_workshop.py --help
pytest -q
python -m py_compile scripts/arbitrate_skills.py scripts/audit_live_codex_capability_surface.py scripts/audit_repo_skill_admission_parity.py scripts/audit_village_tool_workshop.py scripts/migrate_skill_frontmatter_metadata.py scripts/reconcile_plugin_validator_compatibility.py scripts/validate_local_skill_aliases.py scripts/validate_repo_skill_candidates.py scripts/check_private_data_policy.py scripts/check_external_review_hygiene.py scripts/check_secret_hygiene.py scripts/check_public_release.py scripts/generate_skill_catalog.py scripts/generate_skill_vetting_report.py scripts/nullclaw_agent.py scripts/ensure_nullclaw_agent.py scripts/check_wsl_stack_parity.py scripts/nullclaw_desktop.py skill_arbiter\\about.py skill_arbiter\\agent_server.py skill_arbiter\\candidate_parity.py skill_arbiter\\candidate_validation.py skill_arbiter\\external_review_hygiene.py skill_arbiter\\frontmatter_migration.py skill_arbiter\\inventory.py skill_arbiter\\llm_advisor.py skill_arbiter\\local_skill_aliases.py skill_arbiter\\meta_harness_policy.py skill_arbiter\\mitigation.py skill_arbiter\\plugin_compatibility.py skill_arbiter\\privacy_policy.py skill_arbiter\\public_readiness.py skill_arbiter\\secret_hygiene.py skill_arbiter\\self_governance.py skill_arbiter\\threat_catalog.py skill_arbiter\\tool_workshop.py
```

## Village tool workshop

Skills, plugins, MCP servers, local services, databases, and other agent tools
belong to the STARFRAME village workshop. Expert lanes borrow them through
bounded logical leases instead of spawning private copies. The
`agentic-village-tool-workshop` skill and
`scripts/audit_village_tool_workshop.py` validate canonical resource keys,
lease TTL/refcount/return/reap/revoke fields, secret isolation,
repair-before-forge behavior, measured scaling, duplicate-worker snapshots, and
hash-bound persistent-MCP lab evidence. The validator consumes receipts without
activating production ports or modifying the runtime implementation lane.

## Repository layout

- `skill_arbiter/`: runtime package for the local NullClaw agent
- `capability-packs/`: public-safe capability-pack schemas and templates
- `apps/nullclaw-desktop/ui/`: embedded desktop UI
- `scripts/`: entrypoints, generators, and governance utilities
- `skill-candidates/`: overlay skills and candidate skills
- `references/`: generated catalog plus policy/reference material
- `public/`: export staging notes and future public-overlay material
- `tests/`: regression coverage
- `docs/`: project scope and tracker

## Related docs

- [BOUNDARIES.md](BOUNDARIES.md)
- [SECURITY.md](SECURITY.md)
- [CONTRIBUTING.md](CONTRIBUTING.md)
- [SKILL.md](SKILL.md)
- [docs/PUBLIC_EXPORT_WORKFLOW.md](docs/PUBLIC_EXPORT_WORKFLOW.md)
- [docs/PROJECT_SCOPE.md](docs/PROJECT_SCOPE.md)
- [docs/SCOPE_TRACKER.md](docs/SCOPE_TRACKER.md)
- [docs/CAPABILITY_PACKS.md](docs/CAPABILITY_PACKS.md)


### Codex Security Protocol Enforcer

The next Skill Arbiter evolution is active protocol enforcement for Codex expert threads. The candidate skill `skill-candidates/codex-security-protocol-enforcer` defines the Codex cop lane: FINES, three-strike rules, probation/heartbeat consequence recommendations, self-audit, historical backfill, and finance sync for user-time/token-waste accounting.


Skill Arbiter, Codex Security, and PC Control together form the STARFRAME investigative tribunal for expert-thread accountability.
