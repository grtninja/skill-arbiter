# Skill Arbiter Private — Affirmative Boundaries

This is the authoritative private authoring source; the canonical repository
root is `<repo-root>`.

## Scope

Skill Arbiter is the Windows-first NullClaw host-security and governance product
for local skills, plugins, MCP servers, tools, agent workers, curated third-party
sources, capability packs, lifecycle evidence, public-export preparation, and
self-governance.

The product combines a visible desktop operator surface with a loopback-only
arbitration agent. It evaluates executable trust boundaries, preserves current
local-agent continuity, and publishes typed evidence for operator decisions.

## Admitted Governance Lane

Skill Arbiter owns:

- host-local governance for installed, built-in, `.system`, overlay, candidate, and curated third-party skills;
- source-hash-bound STARFRAME overlays and immutable upstream cache evidence;
- capability discovery, candidate validation, composition-risk analysis, policy evaluation, task-scoped executable leases, direct execution receipts, and admission records;
- drift detection, upgrade and reconciliation checks, recent-work prioritization, and generated catalog truth;
- semantic paradox detection across active code, configuration, tests, docs, skills, generated surfaces, and prior instructions, with the newest explicit owner instruction as the active task authority and stale contradictory state rejected before execution;
- detection and evidence for stale interpreters, untracked launchers, browser-launch behavior, hidden-process launch, typosquats, installer substitution, persistence hooks, and hostile tool or resource fan-out;
- operator-mediated quarantine, disable, deletion, process cleanup, remediation confirmation, and public export;
- repository self-governance, privacy validation, release preparation, and the complete `candidate -> validate -> promote -> ledger` doctrine cycle;
- WSL compatibility for the private loopback agent through repository-owned ensure and status helpers;
- Codex, ChatGPT, local Qwen, Continue, VS Code, Copilot, Gemini, and Claude instruction-surface inventory and drift evidence;
- current capability and action-state contracts for Continue-facing local-agent surfaces;
- trusted-folder, local-subagent, reasoning-visibility, owner-lease, patience-window, and resident-heartbeat compatibility surfaces;
- defender-first contribution quests that preserve maintainer coordination, disclosure quality, evidence, and repository boundaries;
- private recursive doctrine promotion through the owning validator, test, document, generated artifact, and ledger surfaces;
- read-only consumption of PC Control stack-health evidence and exact allowlisted MX3 or PC Control loopback status sources;
- public-safe support and security metadata displayed inside the desktop application;
- canonical repository placement from the active host profile (`<repo-root>`); machine-specific drive paths are compatibility examples, not universal mandates;
- the canonical direct STARFRAME model plane on `http://127.0.0.1:1234/v1`, with routing owned by the shim/provider registry and LM Studio as the operator UI/adapter (`/v1/native` is a selected adapter path, not a separate authority; `:2236` is embeddings; `:10000` is the internal device boundary; `:9000` is compatibility service-role-only, never a model route or fallback).

## Runtime Ownership Boundary

- PennyGPT owns cognition, persona, emotional continuity, and user-facing decision synthesis.
- MetaRanker owns model and response affinity arbitration inside its documented contract.
- GuardianTrace owns append-only trust and provenance evidence.
- PC Control owns workstation orchestration, model-route coordination, runtime registry, and cross-repository execution fabric.
- MeshGPT-DDC owns distributed compute orchestration and settlement.
- MX3 Runtime Provider owns MX3 device execution, telemetry, DFP services, and hardware lifecycle.
- Avatar and media repositories own their render, embodiment, animation, and media pipelines.
- Skill Arbiter owns skill and capability governance, admission, inventory, lifecycle-policy validation, and operator evidence.

Skill Arbiter consumes PC Control stack-health evidence without taking over
PC Control's runtime ownership. Skill Arbiter issues hash-bound task-scoped
capability contracts for admitted skills; PC Control or the owning runtime
executes those contracts and returns direct receipts for adjudication,
progression, and trust. Runtime repair, model selection, hardware dispatch,
service restart, and persistent resource-fabric implementation remain with
their owning runtime.

## Local Model And Service Boundary

- `http://127.0.0.1:1234/v1` is the canonical PAIR-proxied STARFRAME model front door.
- LM Studio engines behind PAIR provide the operator-selected local models through the canonical front door.
- `http://127.0.0.1:1234/v1/native` is the selected native-adapter path for the operator-selected local advisor.
- `http://127.0.0.1:2337/v1` is an optional explicitly selected hosted lane.
- `http://127.0.0.1:9000` serves MX3 device, DFP, perception, telemetry, and compatibility capabilities.
- Model inventory provides discovery evidence; operator intent, capability fit, benchmark evidence, and current machine state bind model selection.
- Repository-tracked hardware policy remains host-agnostic through live inventory and placeholders such as `<HOST_PROFILE_ID>`.

## Desktop And Agent Boundary

- Open the visible desktop application before attaching or starting the local arbitration agent.
- Keep `cmd.exe`, `powershell.exe`, and `pwsh.exe` inside intentional, owned helper paths; use the no-shell desktop launch surfaces for operator acceptance.
- Use `scripts/launch_security_console.vbs` and installed `wscript.exe` shortcuts as the accepted desktop launch surfaces.
- Keep terminal helpers available for development and diagnosis with exact ownership and bounded lifecycle.
- Keep browsers, scheduled tasks, PATH changes, worker installation, and runtime placement inside explicit operator actions with visible receipts.
- Run the declared `SkillArbiter-ProcessPolicyGuard` through the resolved sibling `pythonw.exe`, named mutex, cooperative stop event, renewable lease, hard shelf, and private status and event logs.
- Keep cold-start health checks lightweight, cached, and separate from complete inventory or scan work.
- Preserve PC Control `ok`, `pass`, required-service summaries, and degraded-state details as typed health evidence.

## Agentic Lifecycle Boundary

Every skill, plugin, MCP server, tool, worker, subagent, automation, launcher,
supervisor, and resident service follows one closed lifecycle contract.

Before creation or adoption, persist:

- stable owner identity;
- task and lease identity;
- intended lifetime class;
- executable, command, script, launch-specification, and endpoint fingerprints;
- renewable expiration and hard shelf life;
- expected terminal event and concrete stop reason;
- named next-skill handoff when the workflow continues.

After creation or adoption:

- bind PID, creation time, executable identity, command identity, endpoint identity, owner token, lease path, and lease identifier;
- track descendants through identity-bound operating-system handles;
- maintain owner-visible heartbeat and bounded status;
- preserve the same owner, remaining deadline, privacy boundary, and evidence lineage through handoff;
- complete termination, bounded wait, escalation, exact-tree reaping, listener release, unrelated-process survival, and terminal receipt persistence before admitting a replacement generation.

The machine-readable lifecycle contract lives at
`docs/agentic-child-lifecycle-contract.json`. Keep its required fields,
transition semantics, tests, runtime implementation, AGENTS language, generated
catalogs, and operator evidence synchronized.

## Skill And Plugin Boundary

- Treat skill installation and upgrade as executable trust operations.
- Preserve built-in and `.system` skills as immutable upstream evidence.
- Reconcile local overlays additively through exact source hashes, namespace and frontmatter parity, complete-tree preservation, candidate exclusions, and operator-visible admission.
- Keep managed plugin caches immutable and place approved behavior in the repo-owned overlay.
- Bind execution authority to an admitted skill, the current task envelope, the exact runtime lease, and direct invocation evidence.
- Assign custodianship and repair responsibility while keeping village-workshop inventory shared through logical leases and measured capacity.
- Scale workers through current queue, utilization, latency, and service-level evidence.
- Apply the complete governance chain: `skill-hub`, `request-loopback-resume`, `skill-common-sense-engineering`, `usage-watcher`, `skill-cost-credit-governor`, and `skill-trust-ledger`; insert `paradox-conflict-resolver` whenever active task semantics disagree or stale state can steer execution.
- Repair canonical shared resources before creating replacement implementations.

## Security And Response Boundary

- Auto-block known-bad supply-chain signatures with durable evidence.
- Use guarded quarantine where the active operator mode admits it.
- Progress case handling through evidence preservation, quarantine, stripping, rebuild or removal, vector and source audit, documentation, and rescan.
- Bind destructive cleanup to explicit operator confirmation, exact target identity, bounded scope, rollback information, and a terminal receipt.
- Keep white-hat contributions maintainer-safe through overlap review, current evidence, private candidate development, coordinated disclosure, and public-safe remediation.

## Privacy Boundary

- Keep secrets, credentials, usernames, private absolute paths, host topology, raw audit traces, destructive-action records, private modules, raw model output, reasoning content, personal context, employment context, and desktop-local consulting context inside their authorized private lane.
- Use placeholders for exportable repository names, paths, host identities, profiles, and evidence references.
- Publish a per-user Skill Arbiter window checkpoint containing only admitted metadata and status.
- Keep public or cross-repository evidence limited to the exact fields required by the consuming contract.
- Preserve private workstation topology and benchmark artifacts in local profiles and evidence stores.

## Public Export Boundary

- Author public-facing changes in this private repository first.
- Export through `python scripts/export_public_mirror.py` with the exact approved repository, base, branch, payload, and review action.
- Run privacy, public-release, generated-catalog, history, and placeholder checks against the exact export candidate.
- Publish public-shape code, documentation, schemas, and metadata only.
- Keep private provenance and export receipts inside the private repository.

## Cross-Repository Boundary

Skill Arbiter may inspect, inventory, and score skill-related behavior across
repositories and hosts through documented checks and curated references. It may
quarantine or reject a skill or tool surface that targets an admitted private
repository. Each runtime repository remains authoritative for its own execution
semantics, application lifecycle, hardware behavior, and product acceptance.

Cross-boundary corrections update every materially affected governance,
runtime-contract, validator, test, generated catalog, documentation, and
operator-evidence surface together while preserving each repository's ownership.

## Affirmative Completion Boundary

Apply high effort and thorough reasoning. Complete the full authorized objective
across the affected dependency graph. Preserve privacy, authority, lifecycle,
operator state, and exact provenance. Reserve completion for current exact-head
verification, synchronized source and generated surfaces, successful requested
operator workflow, and a precise continuation path for every concrete external
dependency.
