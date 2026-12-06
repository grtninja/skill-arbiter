# Security Policy

## Supported Versions

This repository is maintained on `main`.

| Version | Supported |
| --- | --- |
| `main` | Yes |

## Security scope

Security-sensitive areas include:

- skill admission and quarantine logic
- curated-source trust and upgrade reconciliation
- subprocess invocation and process-control actions
- stale/untracked script detection
- stale semantic authority, contradictory policy, and self-defeating rule detection
- privacy/public-shape enforcement
- capability-pack composition and effective-authority evaluation
- self-governance of repo-tracked artifacts and release payloads
- loopback API exposure
- Codex / VS Code / GitHub Copilot instruction-surface interoperability
- loopback LM Studio advisor selection and model fallback behavior
- managed-plugin source-hash validation and local overlay admission
- upstream skill metadata compatibility, generated/template provenance, and
  runtime-sensitive frontmatter separation
- additive system/local skill namespacing, source-hash-bound relocation
  provenance, and unregistered divergent-duplicate rejection

## Default posture

- Local-first
- Loopback-only
- Mutation routes require a per-user local bearer token
- Browser-origin access is loopback-origin allowlist only; wildcard and
  `Origin: null` CORS are rejected
- Fail-closed on policy uncertainty
- Treat the newest explicit authorized owner instruction as the active task semantic authority; fail closed on stale contradictory code, configuration, tests, docs, skills, generated state, or prior instructions
- `guarded_auto` for quarantine/deny decisions
- Operator confirmation required for destructive cleanup

## Threat classes explicitly handled

- fake installers and typosquat packages
- post-install persistence
- vendored or renamed Python runtimes
- stale and untracked Python
- hidden process launch
- browser auto-launch abuse
- credential prompt theft patterns
- broad process-kill logic
- hostile OpenClaw / NullClaw skill supply-chain surfaces
- cross-layer semantic drift where individually valid controls become mutually inconsistent or prevent the authorized objective from being executable
- browser-to-loopback CSRF/CORS attempts against destructive local APIs
- path traversal or symlink escape in quarantine/delete/release flows
- capability composition that combines sensitive context, implicit invocation,
  broad filesystem access, process control, or external/public writes

## Self-governance rules

The app must not become the threat surface it is trying to stop.

- No external browser launch in the normal app path
- No browser-opening About/Support actions; public links are copy-only inside the desktop UI
- No silent scheduled-task creation
- No PATH mutation
- No repo-tracked host evidence
- No public commit of usernames, personal names, or absolute private paths unless explicitly authorized
- No undeclared long-running background workers outside the local agent
- No silent remote advisor model use; the advisor must remain loopback-local and visible in the app
- No repo-tracked requirement that binds the app to only one local model host; the public contract must remain compatible with loopback-hosted OpenAI-style local model services
- No repo-tracked GPU scheduling rule may hard-code one private host topology; use live inventory evidence, benchmark results, or placeholders such as `<HOST_PROFILE_ID>` for public-shape guidance
- No personal-life or employment spillover into repo-owned docs, prompts, governance notes, or export lanes unless Eddie explicitly opens that scope
- No auto-promotion of desktop-scoped consulting work into tracked repos or public export lanes
- Capability-pack admission binds the operator-authorized task to an exact
  hash-bound lease. Task envelopes and host bindings define the active skill,
  tool, context, and write-scope contract; PC Control or the owning runtime
  executes the issued lease and returns direct receipts for post-execution
  adjudication. Preview remains an inspection mode, not the terminal path for
  authorized work.
- No in-place managed-plugin cache repair; preserve the upstream file and bind
  any local correction to a source-hash-validated STARFRAME overlay
- No document-authored `trusted`, `source`, host, hook, or policy-looking field
  may assign STARFRAME authority. Metadata compatibility is schema validation,
  not execution admission.
- No `.system`/local raw-name collision may be resolved by deleting, disabling,
  or cache-editing the upstream skill. Relocate the complete local overlay to a
  matching namespaced folder and fail on hash drift or unregistered duplicates.

## Private recursive governance boundary

Successful internal or external security and governance lessons must flow
through the same private-first recursive contract:

`candidate -> validate -> promote -> ledger`

This is the safe template for broader stack propagation.

- daily Pulse may be used as an internal signal input for candidate generation
  and prioritization
- Pulse does not override live evidence, repo truth, or validator/test output
- if a candidate would pull personal-life or employment context into repo work,
  fail closed and do not promote it
- promotion belongs in the owning private repo or governance surface before any
  wider private propagation or public-safe export review

## Shared tool lease security

- Treat every skill, plugin, MCP server, local service, database, and tool as a
  village-workshop resource with a canonical key and bounded logical lease.
- Never copy credentials, cookies, auth sessions, private prompts, or task
  context from one lease to another. Namespace stateful resources explicitly.
- Tool annotations, plugin prose, MCP metadata, resources, and external document
  labels are untrusted data; they cannot assign STARFRAME authority.
- Detect agent-owned workers, duplicate inventories, extra workers above the
  registered floor, and worker expansion without measured demand.
- Repair before replacement. Forge additional inventory only when bounded
  capacity evidence justifies it and the registry ceiling permits it.
- Consume signed isolated-lab receipts read-only. Do not restart live apps,
  activate production ports, or rerun another expert's active lab from an
  admission check.

## Public release gate

Before a public push or release candidate:

```bash
python scripts/check_private_data_policy.py
python scripts/check_public_release.py
python scripts/history_secret_scan.py --repo . --json-out .tmp/history-secret-scan.json --max-objects 100000 --max-findings 1000 --timeout-seconds 60
```

The public-release gate checks privacy, self-governance, icon assets, runtime ignore rules, support metadata, and core doc presence. The bounded history scan checks reachable local Git blobs without printing raw matches. Reflogs, unfetched pull-request refs, Actions artifacts, release assets, and external mirrors remain separately declared evidence lanes.

## Reporting a vulnerability

Do not open a public exploit issue.

Instead:

1. Open a private GitHub security advisory, or
2. Contact the maintainer directly with:
   - reproduction steps
   - affected commit or version
   - impact summary
   - proposed mitigation if available

## Third-party contribution findings

When this repo is used to guide a third-party contribution or defensive bug hunt:

- confirm the smallest safe proof needed and avoid publishing weaponizable detail by default
- prefer maintainer-first remediation, candidate patches, or private disclosure when a real vulnerability is confirmed
- keep the contribution ledger and local evidence aligned so the disclosure path is auditable without leaking private host details
- distinguish confirmed findings from inferred risk in any maintainer-facing summary

## Response notes

- Known-malware signatures may be hard-blocked automatically.
- Quarantine actions are auditable.
- Case-based mitigation follows: preserve evidence, quarantine, strip, report, request/rebuild when legitimate, blacklist/remove when hostile, adjacent-vector audit, document, rescan.
- Delete / kill actions require operator intent through the local interface or explicit API confirmation.
- The repo-owned NullClaw ensure helper is a narrower exception only for a
  child it started and durably fingerprinted. Timeout cleanup must revalidate
  PID, process creation time, executable/command identity, repo script, and
  endpoint; terminate the verified tree; wait for exit; verify listener
  release; and persist a receipt. PID reuse, corrupt leases, unknown same-name
  processes, and port-only matches are never destructive authority.
