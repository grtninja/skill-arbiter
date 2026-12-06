# skill-arbiter Project Scope

This document is the canonical high-level scope for `skill-arbiter`.

## Product identity

`skill-arbiter` is a Windows-first NullClaw host security app with:

- embedded desktop operator UI
- repo-local Electron dependency for managed security-console startup flow
- loopback-only local arbitration agent
- durable owner/task-bound native agent startup with PID creation-time,
  executable/command, repo-script, and endpoint fingerprints plus verified
  terminate/wait/listener-release receipts on startup failure
- curated-source discovery and upgrade reconciliation
- Codex app, VS Code, and GitHub Copilot instruction-surface interoperability tracking
- local Codex config and loopback LM Studio coding-model interoperability
- loopback-hosted OpenAI-compatible coding-model interoperability across LM Studio, MemryX shim lanes, and other local model software
- meta-harness authority semantics where PAIR-proxied `:1234` is the canonical model front door (LM Studio engines on `:1235+` behind it), `:2337` is optional and explicitly selected, and `:9000` is MX3 service-role-only
- explicit desktop startup acceptance where empty shell windows are a hard failure, including transient startup flash
- direct windowless `pythonw.exe` process-policy-guard startup with no resident shell parent, named single-instance/stop controls, and bounded off-system-drive private logging
- active threat suppression for hostile skills and related automation surfaces
- deterministic semantic paradox detection that isolates contradictory active claims, binds the newest explicit owner instruction as task authority, rejects stale state, and returns an exact repair core before execution resumes
- strict self-governance and public-shape publication controls
- canonical private-first authoring with a governed public-mirror export lane
- branded desktop launch surfaces, support/about metadata, and public-release readiness checks
- case-based mitigation workflow for quarantine, strip, rebuild, blacklist, and rescan loops
- layered operator UI with explicit startup, critical queue, active finding, mitigation, and evidence layers
- ownership and legitimacy scoring for official built-ins, repo-owned skills, candidate-only skills, and unowned local installs
- read-only PC Control stack-health integration with explicit required-service and degraded-state evidence
- distinct Skill Arbiter core-app identity and per-user startup/refresh checkpoints, with read-only live provenance for the latest successful LM Studio Qwen handoff and MX3 last verified work
- source-validated MX3 named multiple-input capability evidence that remains explicitly separate from hardware-execution proof
- governed capability-pack composition above individual skills, with public-safe templates, private-instance boundaries, effective-policy evaluation, task-scoped executable leases, and direct execution adjudication

## Current operating truth

- The app has a valid standalone local lane for inventory, baseline reconciliation, attribution, and mitigation.
- The app is only fully effective when the surrounding work is being driven by Codex app or GitHub Copilot instruction surfaces.
- Collaboration learning, skill-game progression, and upgrade/consolidation recommendation lanes are part of the harness in this app; real Codex/Copilot-driven work improves their evidence quality, but they are not legacy or out-of-scope systems.
- Quest-grade execution tracking is in scope: substantial governed work should be representable as a human-readable request-to-result path with steps, checkpoints, deliverables, and evidence.
- AI/agent-assisted output remains advisory and fallible; operator review is part of the scope, not an optional extra.
- Public release work now flows private-first: the private repo is authoritative, and the public repo is a validated export target rather than the main authoring surface.

## Scope lanes

- Local skill inventory and baseline reconciliation
- Curated-source and threat-matrix discovery for OpenClaw / NullClaw surfaces
- Admission, quarantine, and operator-confirmed remediation
- Source-controlled compatibility profiles for attributable upstream skill
  metadata, with generated/template parity and separate runtime admission
- Additive `.system`/local skill alias governance with candidate simulation,
  source-hash pins, complete-tree relocation, and fail-closed duplicate checks
- Village-workshop inventory and logical-lease governance for skills, plugins,
  MCP servers, local services, databases, and tools, including duplicate-worker
  detection, measured scaling, repair-first lifecycle, and hash-bound lab receipt
  admission without runtime activation
- Case-based mitigation and adjacent-vector follow-through
- Privacy/public-shape enforcement
- Private-source to public-mirror export governance
- Self-governance and release-surface auditing
- Cross-layer semantic conflict, supersession, and stale-authority detection across code, configuration, tests, docs, skills, generated surfaces, and task instructions
- Public support/about surfacing without browser auto-launch
- Cross-repo recent-work relevance for skill prioritization
- Local loopback coding-model advisor integration for short coding-security guidance, with Qwen preference by default
- Local-compute evidence contracts for cooperative GPU workloads, including
  inventory-derived device ordering, asymmetric split sweeps, and
  strongest-local-device baselines without repo-tracked private topology
- Meta-harness authority alignment for canonical direct STARFRAME `1234` (LM Studio operator UI/adapter), optional explicitly selected `2337`, and service-role-only MX3 `9000`
- SkillHub discovery-only intake, source reputation tracking, and bounded marketplace alignment
- Bounded OpenJarvis-style governance roles for scheduling, critique, QC intake,
  archive stewardship, and guarded tuning
- Quest runtime for chaining skills into usable outcomes and rolling per-skill quest XP into cumulative agent progression
- Capability-pack schema, composition-risk, lease issuance, and execution-adjudication contracts; execution remains owned by the runtime/control-plane repositories and is driven by the issued task lease
- Bounded core-app evidence aggregation from exact allowlisted loopback GET routes and a repo-private owner snapshot; no source-runtime restart, model load, raw model content, or hardware dispatch is owned here

## Out of scope

- Ownership of runtime inference execution in STARFRAME or MX3 repos
- Ownership or activation of persistent MCP/plugin/service runtime workers;
  Skill Arbiter owns admission policy, not the runtime inventory process
- Persona execution ownership
- Remote bind/listen behavior for the local agent
- Automatic destructive cleanup without operator confirmation

## Wave 1 alignment artifacts

- `docs/BOUNDED_PIPELINE_ROLE_CONTRACT.md`
- paired private control-plane implementation plan (kept outside this public repo)

See `docs/SCOPE_TRACKER.md` for current completion state.

## R-03-F1 candidate
Skill installation must inventory without link following, reject reparse/link/escape/case collision and size ceilings, stage under destination parent, hash/admission validate, then atomically replace with rollback preservation.
R-03-F1 extends that guard to the canonical skills root, every existing parent component, operation-private control/staging/rollback paths, destructive cleanup identity checks, control-file reads/writes, and removal targets.

R-03-F1 rollback ordering is explicit: if replacement fails after the known-good destination moves into the operation rollback directory, rollback restore completes and is identity/reparse-checked before any operation-directory cleanup.

R-03-F1 follow-up: filename-only CLI control names are joined only after skills-home admission; arbitrary absolute joined paths remain rejected.

R-03-F1 follow-up v2 closes the control-file check-to-use race: the first admitted skills-home identity is carried across the preflight-to-handle handoff, and reads and writes stay on the same identity-checked leaf descriptor while the admitted root/parent handle chain remains pinned. Windows pins directory components with `CreateFileW`, no delete sharing, and `FILE_FLAG_OPEN_REPARSE_POINT`, then opens or creates the filename-only leaf with native `NtCreateFile` relative to the verified parent through `OBJECT_ATTRIBUTES.RootDirectory`; `OBJ_DONT_REPARSE`, `FILE_OPEN_REPARSE_POINT`, pointer-sized `UNICODE_STRING`/`IO_STATUS_BLOCK`/`OBJECT_ATTRIBUTES` declarations, final-path/identity checks, and the absence of any absolute-path leaf fallback are required. Rejected new-leaf cleanup uses the SDK's one-byte `FILE_DISPOSITION_INFO.DeleteFile` `BOOLEAN`, checks `SetFileInformationByHandle`, and runs every leaf/root closure path even if deletion marking fails. POSIX uses directory-relative `O_NOFOLLOW` opens and `fstat` identity checks. Root, parent, leaf, hardlink, final-path, and identity changes fail before payload I/O, including verified no-follow creation of an initially missing control file.
