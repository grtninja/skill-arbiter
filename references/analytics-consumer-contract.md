# Analytics Consumer Contract

How skill-game analytics flow from any agent's completed work to Eddie's UI.
Status: proven end-to-end on `muse/quest-e2e-proof` (PR TBD).

## The doctrine

- A quest completes — and earns XP — only on a **full plugin progression +
  acceptable critic pass**. Fail-closed routes to retry with **no XP**.
- **Every** recorded quest and every skill-game score event emits a portable
  **analytics receipt** (`starframe.analytics_receipt.v1`). The ledger is the
  XP-of-record; the receipt is the analytics-of-record.

## Producers (emission)

| Producer | Where | Emits |
|---|---|---|
| `skill_arbiter/quest_runtime.record_payload` | Python API or `POST /v1/quests/record` | quest receipt (quest_id, chain_id, outcome, critic_pass, skills_used, checkpoints done/total, xp_awarded, ledger delta) |
| `scripts/skill_game.record_score_event` (via `skill_game_runtime.record_payload`) | Python API or `POST /v1/skill-game/record` | score-event record in the ledger's `recent_events` |
| Any agent, anywhere | receipt JSON | `AnalyticsReceipt` — construct locally, hand to a relay |

Receipts are validated by `AnalyticsReceipt.from_dict` /
`skill_arbiter/analytics.validate_receipt_payload`: wrong schema, missing
`agent_id`/`quest_id`, or an unknown outcome is rejected. No receipt, no
analytics — fail closed.

## Transports

1. **Direct (local agents):** call `record_payload` / `record_score_event`
   with explicit `ledger_path` + `path`. The receipt is emitted to the audit
   log automatically.
2. **Loopback HTTP (local UI + local agents):** `POST /v1/quests/record`
   (accepts `critic_pass`, `agent_id`) and `POST /v1/skill-game/record`.
   The loopback server binds 127.0.0.1/::1 only — by design, never exposed.
3. **PR-thread relay (cloud agents — Codex):** Codex cloud cannot reach the
   loopback runtime, so it never touches the ledger today — this is why
   Codex completions have historically produced no analytics. The relay
   pattern: Codex emits the receipt as JSON in its PR thread handoff; a
   local relay (Muse on the hardware, or the pr-thread-watch automation)
   validates it with `validate_receipt_payload` and submits it through
   transport 1 or 2 with `agent_id="codex-cloud"`. The relay — not the cloud
   agent — is the trust boundary: receipts are validated before ingestion,
   and XP is still only minted by the local runtime on the doctrine's terms
   (critic pass required for success, zero XP on fail-closed).

## Consumers (UI)

| Surface | Endpoint | Renders |
|---|---|---|
| Desktop skill-game panel | `GET /v1/skill-game/status` | level, XP, streak, quest counts, top skills, active chains, `recent_events` feed |
| Desktop quest view | `GET /v1/quests/status` | quest count, completion rate, per-chain activity |
| Desktop audit feed | `GET /v1/audit-log` | `analytics_receipt` + `quest_record` + `skill_game_record` events |

`apps/nullclaw-desktop/ui/modules/app_runtime.js` (`refreshSkillGame`) is the
reference consumer: poll `/v1/skill-game/status`, render aggregates + feeds.

## Shared event taxonomy (the fix for zero consistency)

Four surfaces disagreed because each ran its own taxonomy: Codex cloud
reported "Skills used: 0" while OpenClaw local reported 315, Codex labeled
all 71 plugin calls "Computer Use", and turns/messages/chats were counted
three different ways (Turns 3,330 vs Messages 596 vs Total chats 9,479).
The shared taxonomy ends this: **one event shape, one ledger, one
aggregation.**

`starframe.skill_use_event.v1` — one event per skill execution:

| Field | Meaning |
|---|---|
| `skill_name` | Exact skill identity (e.g. `$skill-hub`). Never collapsed into a generic label. |
| `plugin_id` | Owning plugin package, when the skill ran as part of one (e.g. a quest-chain plugin from PR #60). |
| `chain_id` / `quest_id` | Chain and quest attribution for the run. |
| `agent_id` / `host_id` | Which agent on which machine. Player-agnostic: OpenClaw, Codex, Muse, local models all play. |
| `outcome` | `started` / `completed` / `failed`. A skill inside a fail-closed quest records `failed` with zero XP — its identity is preserved, its reward is not. |
| `xp_awarded` | Per-skill XP from this run (quest awards only; zero on fail-closed). |
| `duration_ms` | Wall-clock skill execution time, when known. |

Write path: `analytics.build_skill_use()` → `analytics.emit_skill_use()`
appends to the shared ledger (`state_root/analytics-ledger.jsonl`).
Quest recording emits one event per skill in `skills_used`
(`quest_runtime.record_payload`). Cloud agents that cannot reach this
machine hand event dicts to a local relay, which validates
(`SkillUseEvent.from_dict`) and emits here.

Read path: `analytics.skill_usage_summary()` is the **one** aggregation
every surface reads, served at `GET /v1/analytics/skill-usage`: per-skill
runs/completed/failed/XP, per-plugin and per-agent rollups, with
`coverage_from` marking when this taxonomy started recording. Earlier
history lives in the legacy surfaces and must not be mixed into these
counters.

Provenance: collapsing skill names into a generic label (Codex's
"Computer Use") destroys the audit trail — actions cannot be attributed
to skills, the trust ledger cannot score what it cannot see, and operator
oversight goes blind. The taxonomy's `skill_name` / `plugin_id` /
`chain_id` / `quest_id` / `agent_id` fields exist so every run stays
attributable end to end: execution → ledger → trust scoring → oversight.

## Schema registry

| Schema | Dataclass | Purpose |
|---|---|---|
| `starframe.analytics_receipt.v1` | `contracts.AnalyticsReceipt` | Quest completion (critic-gated) |
| `starframe.skill_use_event.v1` | `contracts.SkillUseEvent` | One skill execution, identity preserved |
| `starframe.skill_usage_summary.v1` | `analytics.skill_usage_summary()` | Canonical per-skill aggregation |

## Canonical metric definitions

| Metric | Definition | Notes |
|---|---|---|
| skill run | One `skill_use` event with outcome `completed` or `failed`. | Not a chat message, not a model turn. |
| plugin call | One `skill_use` event with a non-empty `plugin_id`. | Codex's "Computer Use" bucket maps to named skills via the relay, not a generic label. |
| quest completion | One `analytics_receipt` with `outcome=success` and `critic_pass=true`. | Fail-closed quests are completions of nothing; they still emit forensic events. |
| turn | One agent action cycle (model call + tool use). | Surface-specific; not part of this taxonomy. |
| message / chat | UI-layer counters. | Surface-specific; not part of this taxonomy. |

Cross-surface mapping (Eddie's screenshots, 2026-09-27): OpenClaw's
"Total skills used: 315" and Codex's "Skills used: 0" counted different
things with different taxonomies. Under the shared ledger both agents'
runs land in the same `analytics-ledger.jsonl`, attributed by `agent_id`,
and both surfaces read the same `/v1/analytics/skill-usage` aggregation —
one definition of a skill run, one identity per skill.

## What remains (Codex / hardware)

- The PR-thread relay ingester is specified here but not built: it needs to
  run on hardware beside the loopback agent (Codex's lane).
- Quest-log/ledger identity reconciliation across `LOCALAPPDATA` vs
  `CODEX_HOME` on Windows (punted from PR #59 lane 4) still needs Codex's
  on-metal pass; analytics receipts carry `agent_id` + `host_id` so
  reconciled entries stay attributable.
- No merges without Eddie's direction; no public export of receipts
  (they can name private skills — private boundary applies).
