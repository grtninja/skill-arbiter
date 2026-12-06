# Governed capability packs

Skill Arbiter now treats a role package as a first-class **composition and
admission object** above individual skills.  The design is vendor-neutral: a
provider plugin can be imported as a candidate, but it cannot execute merely
because it has a familiar manifest shape.

## Authority hierarchy

```text
Company Pack       institutional privacy and source rules
Workflow Pack      repeatable stages, handoffs, and evidence
Capability Pack    role + admitted skills + tools + context boundaries
Task Envelope      the operator's request, narrowed for this task
Capability Lease   the exact effective authority, issued, executed, and audited
```

The pack is an exoskeleton, not an identity.  It does not replace a PennyGPT
repo lead, quest record, SkillHub route, PC Control role, or runtime profile.
Runtime scheduling and model selection remain outside this repository.

## Three artifacts

- **Template**: public-shape, portable, and free of usernames, absolute paths,
  host IDs, connector IDs, secrets, and literal local endpoints.
- **Instance**: private, deployment-specific, and resolved against a host,
  role, source ACL, and installed skill digests.  Private instances belong
  under `skill_arbiter/private/` and are excluded from public export.
- **Lease**: task-scoped and temporary. It records the pack/version, task
  envelope, actor, effective skills/tools/context, approvals, hashes, audit
  reference, and expiry. Preview remains available for inspection; `issue`
  produces an active hash-bound lease only when the task envelope supplies a
  future RFC3339 UTC `expires_at` timestamp. Skill Arbiter rechecks expiry at
  execution adjudication before producing receipt or reward evidence.
  The owning runtime must also check expiry before execution. Preview-only
  sentinel values such as `task-completion` never grant active authority.

## Effective policy

The evaluator computes a narrowing intersection:

```text
host policy ∩ role assignment ∩ capability pack ∩ task envelope
          ∩ source-system ACL ∩ current binding availability
```

Denies are unioned and the strictest approval requirement wins.  Retrieved
documents, websites, issue bodies, emails, screenshots, and model output are
context, never authority.  A task envelope cannot add a skill, action, or
context source that is absent from the pack.  Missing required bindings and
ambiguous policy fail closed.

Composition checks cover sensitive context combined with external writes,
implicit invocation plus mutation, broad filesystem plus public writes,
process control plus filesystem mutation, credential-bearing context plus
network egress, recursively implicit routers, duplicate skill references,
unresolved private runtime profiles, and task write scopes outside declared
tool resources.

## Repo surfaces

- `skill_arbiter/capability_packs.py` — typed normalization, deterministic
  hashes, composition-risk checks, effective-policy calculation, catalog
  loading, lease previews, active lease issuance, and execution adjudication.
- `capability-packs/schemas/` — public JSON schemas for packs and leases.
- `capability-packs/templates/` — public-safe role templates.
- `GET /v1/capability-packs` and `GET /v1/capability-packs/{id}` — catalog and
  manifest inspection.
- `POST /v1/capability-packs/evaluate` and `/simulate` — inspection and policy evaluation.
- `POST /v1/capability-leases/preview` — non-executing lease inspection.
- `POST /v1/capability-leases/issue` — issue the active task-scoped execution contract.
- `POST /v1/capability-leases/adjudicate` — compare direct execution receipts with the issued lease.

Active issuance resolves the pack ID under the repository-owned private
capability-pack directory. Inline issue payloads must match that trusted
instance hash; missing provenance, public templates and modified copies
cannot issue. Inline evaluation and preview remain non-executing.

All POST routes retain the loopback bearer-token contract. An issued active
lease carries the exact authority for the authorized task to PC Control or the
owning runtime. Unresolved or blocked results remain typed evidence with an
exact repair path rather than a substitute completion.

## Candidate workflow

```text
candidate → normalize → validate → private instance/lock
         → task envelope → active lease → runtime execution
         → direct receipt → adjudication → progression/ledger
```

Evaluation and preview are inspection surfaces. Authorized execution proceeds
through the issued task lease and owning runtime. Skill usage and quest
progression are derived from direct execution receipts rather than agent-authored
claims. Quest success also requires an acceptable critic pass; positive
progression requires a verified compliant receipt and a passing enforcer.
The scoring boundary rechecks the persisted receipt, and per-skill
analytics retain only verified observed skills. Failed compliant work is
neutral; governance consequences remain penalties even when a quest fails.

## Expiry contract

Active issuance requires an absolute UTC `expires_at` later than the current
UTC clock. Missing, symbolic, malformed, timezone-naive, non-UTC, and already
expired values block issuance. Both `Z` and `+00:00` are accepted, including
fractional seconds. Adjudication rejects a lease at or after its deadline,
before recording adjudicated usage or returning reward eligibility.

The lease schema requires `expiresAt` for every lease. Its active-status
condition requires a UTC date-time; non-executing previews can retain
symbolic values such as `task-completion`. Schema validation checks shape,
while the evaluator and adjudicator compare the deadline with the clock.

This source candidate stacks PR #50's four expiry commits on the integrated
private-provenance and receipt contract. Synthetic tests qualify issuance,
adjudication, schema, receipt, critic, reward, and analytics behavior.
Owning-runtime enforcement before execution and visible desktop acceptance
still require separate runtime qualification.
