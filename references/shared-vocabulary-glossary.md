# Shared vocabulary: Skill Arbiter ↔ ASIM

The same words mean different things in Skill Arbiter and in ASIM, and an
agent told to "route the task" cannot tell from the bare word which
mechanism is meant. This glossary is the shared mapping. The definitions
here are identical in both repos: this file and
[asim-private `SHARED-VOCABULARY.md`](https://github.com/grtninja/asim-private/blob/main/SHARED-VOCABULARY.md)
carry the same terms with the same definitions, cross-linked.

Rule for writers: never use a bare `router`, `route`, `chain`, `ledger`,
`admission`, or `orchestration` where two of the meanings below could
apply. Qualify it on first use in the sentence (`skill router`,
`model route`, `baseline chain`, `trust ledger`, `skill admission`,
`L6 orchestration`).

## Routing: two routers, no overlap

- **Skill routing** (Skill Arbiter): prompt → skills. The Arbiter's
  `skill_arbiter/skill_router.py` (`route_prompt`) scores prompt tokens
  against skill frontmatter descriptions, selects admitted skills, and
  appends a skill-routing event to telemetry. It never selects a model
  endpoint. Wired as a Codex `UserPromptSubmit` hook and as an MCP
  server. Say "skill router" / "skill-route", never bare "router",
  when this is meant.
- **Model routing** (ASIM L1): work → endpoint + quant. ASIM
  `layers/L1-model.md` selects the right model and route for the work
  against the endpoint topology. It never selects a skill. Say "model
  routing" / "model-route", never bare "router", when this is meant.
- **Model route** (ASIM L1): the `(model_id, route)` pair itself — the
  route-catalog key, carrying quant. PAIR `:1234` is the consumer front
  door; `:1235+` are per-machine LM Studio engines behind it. A skill
  routing event may carry a model route (see below); the two are
  related, not interchangeable.
- **Subagent delegation** (ASIM L6, not a routing): a parent agent
  spawning bounded, self-contained worker tasks. "Subagent routing"
  in older Arbiter prose means this delegation, not skill routing and
  not model routing; new prose says "delegation".

### Model route in skill-routing events

Where a skill implies a model route, a skill-routing event
(`starframe.skill-routing.event.v1`) may carry it as an optional field:

```json
"model_route": {"model_id": "<model id>", "route": "<route>"}
```

The field is optional and absent when the caller supplies none, so
existing telemetry consumers are unaffected. `routing_analytics`
ignores it; it is carried, not aggregated. A full migration — making
the field required, backfilling historical events, and joining it to
ASIM L1 route-catalog receipts — is still owed and is not claimed
here; it needs a schema version bump (`event.v2`) and a consumer audit
first.

## Orchestration: a layer, a skill, and local scripts

- **Orchestration** (ASIM L6): the delegation contract —
  `layers/L6-orchestration.md`. Parent agents spawn workers with
  bounded, self-contained tasks; concurrent lanes never share a
  checkout (one worktree per lane); work reports receipts; a
  repo-local fallback (status script + manual-resume doc) survives a
  runtime outage. Say "L6 orchestration" when this contract is meant.
- **`multitask-orchestrator`** (Arbiter skill): one step of the
  baseline chain, used when the work has two or more independent
  lanes inside a single agent turn. It is a skill, not the L6 layer:
  running the skill does not satisfy L6, and L6 conformance does not
  require the skill.
- **Repo-local orchestrator**: a script or lane inside one repo that
  coordinates that repo's own work (for example a fleet or build
  lane). It is L6 orchestration only if it meets the L6 contract
  (bounded tasks, no shared checkout, receipts, fallback); otherwise
  it is just a local script, and must not be cited as L6 evidence.

## Chain: three chains

- **Baseline chain** (Arbiter): the mandatory skill order in
  `references/default-skill-system.md` — `skill-hub` first, then
  `request-loopback-resume`, `session-logs`, `multitask-orchestrator`,
  and the remaining gates through `skill-arbiter-lockdown-admission`,
  ending in quest + XP recording. The admitted set is the pool the
  skill router draws from for this chain.
- **Quest chain**: the ordered steps of one quest record (one request,
  declared chain, steps, checkpoints, usable final outcome,
  deliverables, evidence; `skill_arbiter/quest_runtime.py`). Every
  quest chain instantiates the baseline loop; it is not itself the
  baseline chain. Its priority order lives in
  `references/skill-priority-chain-contract.json`.
- **Plugin chain.json**: a managed-plugin quest-chain contract file,
  `plugins/quest-chains/<id>/1.0.0/chain.json` (for example
  `hive-mind-observation`). It defines one plugin's quest progression;
  it is a contract artifact, not the baseline chain and not a quest
  record. A chain.json becomes a default step only after skill
  admission — candidate status is not chain membership.

## Ledger: four ledgers, one non-ledger

- **Trust ledger** (Arbiter; ASIM L3 conformance): per-skill trust
  history — who admitted it, from what source, at what hash.
  Maintained by the `skill-trust-ledger` skill. This is the ledger
  ASIM L3 means when it requires "what the trust ledger says".
- **Capability ledger** (Arbiter): the composition/admission layer
  above skills (`skill_arbiter/capability_ledger.py`,
  `capability_packs.py`). Capability packs compose skills; the
  Arbiter itself never activates a pack. Distinct from the trust
  ledger: trust is per-skill history, capability is pack composition.
- **SkillHub source ledger** (Arbiter):
  `references/skillhub-source-ledger.md` — the current source posture
  (which sources are live, what they evidence). About sources, not
  about per-skill trust or pack composition.
- **Analytics ledger** (Arbiter):
  `state_root/analytics-ledger.jsonl` — the shared taxonomy ledger
  from `references/analytics-consumer-contract.md`, where quest
  receipts and skill-game score events land under one event shape.
- **Routing telemetry is NOT a ledger**: `skill-routing-events.jsonl`
  holds prompt-hash-only skill-selection events and derived
  analytics. It is telemetry (observed, per-machine, re-derivable),
  not an admission or trust record. Never cite a routing event as
  ledger evidence that a skill was admitted or trusted.

## Admission: three admissions

- **Skill admission** (Arbiter; ASIM L3 gate): candidate → auditor
  (`skill-auditor`) → lockdown admission
  (`skill-arbiter-lockdown-admission`) → installed. Only admitted
  skills run through the governed path, and Starframe-PC-Control's
  invoke path returns 404 for anything unadmitted. This is the
  admission ASIM L3 names as its authority.
- **Source admission** (quest scope): admitting an observation
  source into a quest chain — for example, the Hive Mind quest's
  `plan-source-admission` / `admit-source` steps admit a Bluesky,
  Nostr, Mastodon, Lemmy, Reddit, Hacker News, or GitHub Events
  source, recording authority, transport, cadence, and freshness.
  Admitting a source does not admit a skill, and a skill admission
  does not admit a source.
- **MCP/plugin admission** (managed-plugin scope): admitting a
  managed-plugin overlay via `starframe-managed-plugin-admission`,
  requiring a source-hash-bound local overlay instead of editing the
  cache. It gates one plugin's overlay, not the skill set and not a
  quest source.

## Ambiguous phrases, resolved

| Before (ambiguous) | After (this change) | Why it was ambiguous |
|---|---|---|
| "The admitted set is the chainable pool the router draws from." | "The admitted set is the chainable pool the skill router draws from." | Bare "router" reads as model routing (ASIM L1) as easily as skill routing; bare "chainable" hides which chain. |
| "The router picks the chain's entry point." | "The skill router picks the baseline chain's entry point." | Same collision, plus baseline chain vs quest chain vs plugin chain.json. |
| "Fail-closed … it routes to retry, not to XP." | "Fail-closed … it skill-routes back to retry, not to XP." | "Routes" could mean a model re-route or a delegation retry; it is the skill chain looping back. |
| "Keep subagent routing local-first." | "Keep subagent delegation local-first." | "Subagent routing" is L6 delegation, not either router; the old wording sent readers to the wrong mechanism. |
| "Use `multitask-orchestrator` when the work has two or more independent lanes." | "Use `multitask-orchestrator` (a baseline-chain skill, not ASIM L6 orchestration) when …" | The skill name contains "orchestrator", inviting a read as the L6 layer. |
| ASIM L3: "the admission authority: router, baseline chain, trust ledger …" | "the admission authority: skill router, baseline chain, trust ledger …" | In an ASIM doc, bare "router" defaults to L1 model routing. |
| ASIM L1: "Model routing: selecting the right model/route for the work." | "Model routing (not skill routing): selecting the right model/route for the work." | The L1 sentence is correct but unguarded; a reader arriving from Arbiter docs meets "routing" first as skill routing. |
