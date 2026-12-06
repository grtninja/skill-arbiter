# Skill Game E2E Proof — quest analytics + shared taxonomy

Date: 2026-09-27. Branch: `muse/quest-e2e-proof` (worktree
`~/workspace/wt-quest-e2e-proof`), from `main` at `045fa9c`.
Intended PR base: `main`, to merge after PRs #59 and #60.

Quest chain exercised: `skill-admission-pipeline` (PR #60, 10 checkpoints
walking receive → plan → set goal → entry skill → chain →
fail-closed/complete → recheck → repeat). Eight skills per run.

## What this proves

Eddie's directive: the skill game only survives if real skill chains and
quests are completable as plugins, every agent plays, and analytics
actually land. The inconsistency to kill (his screenshots, 2026-09-27):
Codex cloud "Skills used: 0" vs OpenClaw local "Total skills used: 315"
with real skill names, Codex's 71 plugin calls all labeled
"Computer Use", and Turns 3,330 vs Messages 596 vs Total chats 9,479 —
four surfaces, four taxonomies, no shared ledger.

## Doctrine enforcement (runtime)

- `outcome="success"` requires `critic_pass=True`; otherwise `record_payload`
  raises `ValueError`.
- Failed / fail-closed quests award **zero** per-skill XP and **zero** ledger
  XP; they still record forensic quest + ledger + analytics events.
- Quest records carry `agent_id` and `critic_pass`.
- Completed quests emit a portable `starframe.analytics_receipt.v1`
  (agent, quest, chain, outcome, critic, skills, checkpoints, XP, evidence)
  into the audit log — the cloud-relay handoff format.

## Shared taxonomy + shared ledger (the zero-consistency fix)

- `starframe.skill_use_event.v1`: one event per skill execution carrying
  `skill_name` (exact identity — never collapsed to "Computer Use"),
  `plugin_id`, `chain_id`, `quest_id`, `agent_id`, `host_id`,
  `outcome` (started/completed/failed), `xp_awarded`, `duration_ms`.
- Every quest recording emits one event per skill in `skills_used`
  (`quest_runtime.record_payload` → `analytics.emit_skill_use`).
- All events append to one shared ledger:
  `state_root/analytics-ledger.jsonl` (every agent writes directly or via
  a validating local relay; every surface reads).
- One canonical aggregation every surface reads:
  `analytics.skill_usage_summary()` served at
  `GET /v1/analytics/skill-usage` — per-skill runs/completed/failed/XP,
  per-plugin and per-agent rollups, `coverage_from` marking taxonomy start.
- Canonical metric definitions live in
  `references/analytics-consumer-contract.md` (skill run vs plugin call vs
  quest completion vs turn vs message/chat).

## Exact proof outputs (scripted run, 2026-09-27)

POSITIVE (success + critic pass, 8 skills, 10 checkpoints):
- quest per-skill awards: skill-hub 245 XP (primary anchor + first-use
  discovery), seven others 235 XP each → **1,890 total per-skill quest XP**
- skill-game ledger xp_delta: **+1,000** (bounded cap)
- skill-use events emitted: **8**, all outcome `completed`, each carrying
  quest_id, chain_id `skill-admission-pipeline`,
  plugin_id `quest-chains/skill-admission-pipeline/1.0.0`, agent
  `muse-proof`, xp matching the awards
- summary: total_runs 8, by_agent {muse-proof: 8};
  top: (skill-hub, 1 run, 1 completed, 245 XP)

NEGATIVE (fail-closed):
- skill awards: `[]`; ledger xp_delta: **0**
- skill-use events: **2**, outcome `failed`, xp_awarded **0**
  (identity preserved, reward denied)

CRITIC GATE:
- `record_payload(outcome="success")` without `critic_pass=True` raises
  `ValueError: quest success requires an acceptable critic pass
  (critic_pass=True)`

LEDGER: 10 lines in `analytics-ledger.jsonl`, all schema
`starframe.skill_use_event.v1` (8 completed + 2 failed).

## Test results (2026-09-27)

- `tests/test_quest_analytics_e2e.py`: **10 passed** (5 quest/analytics
  E2E + 5 shared-taxonomy/ledger).
- Full suite: **600 passed, 18 skipped** (3 files excluded from
  collection — pre-existing missing `psutil` in this environment:
  `test_agentic_child_lifecycle_contract.py`,
  `test_ensure_nullclaw_agent.py`, `test_nullclaw_agent_shelf_life.py`;
  unrelated to this change).
- `python3 -m py_compile` on all touched modules: clean.
- `scripts/check_private_data_policy.py --staged`: passed.
- `git diff --check`: clean.

## Files

- `skill_arbiter/analytics.py` (new): receipts + skill-use emission,
  ledger read, canonical `skill_usage_summary()`.
- `skill_arbiter/contracts.py`: `SkillUseEvent` /
  `starframe.skill_use_event.v1`, `AnalyticsReceipt` /
  `starframe.analytics_receipt.v1`.
- `skill_arbiter/paths.py`: `analytics_ledger_path()` (shared ledger).
- `skill_arbiter/quest_runtime.py`: critic gate, zero-XP fail-closed,
  `agent_id`/`critic_pass`/`plugin_id` on records, per-skill event emission.
- `skill_arbiter/skill_game_runtime.py`, `scripts/skill_game.py`:
  zero-XP fail-closed in the ledger.
- `skill_arbiter/agent_routes.py`: `GET /v1/analytics/skill-usage`;
  `critic_pass`/`agent_id` accepted on quest record.
- `skill_arbiter/agent_server.py`: imports `skill_usage_summary` for the
  route module.
- `references/analytics-consumer-contract.md` (new): taxonomy, schemas,
  canonical metrics, cross-surface mapping, cloud relay spec.
- `tests/test_quest_analytics_e2e.py` (new): 10 tests.

## Remaining (not in this lane)

- PR-thread relay ingester: specified in the consumer contract, not built
  (Codex's lane — runs on hardware beside the loopback agent).
- Actual `chain.json` from `~/workspace/wt-work-chains` executed by a proof
  harness rather than mirrored constants (test mirrors the 10 checkpoints).
- PR #59 lane-4 reconciliation on merge: atomic quest-log writes, streak
  fix, missing-report neutral handling, LOCALAPPDATA vs CODEX_HOME
  identity reconciliation on Windows (Codex on-metal).
- Commit, push, open PR (never merge) — pending Eddie's direction.
