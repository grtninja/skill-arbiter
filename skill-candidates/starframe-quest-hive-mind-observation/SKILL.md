---
name: starframe-quest-hive-mind-observation
description: Execute the Hive Mind Observation quest chain — source admission to measured Big Picture clouds.
---

# Starframe Quest: Hive Mind Observation

This skill is a **candidate**. It must be audited and admitted before it is treated as a default chain step.

## Contract source of truth

The immutable upstream evidence for this quest is:

- `plugins/quest-chains/hive-mind-observation/1.0.0/chain.json`

Never edit the chain in place. A changed quest ships as a new chain version (new `1.0.0`-style directory), never a silent in-place mutation. The chain file is read-only at runtime; the runtime writes status (`pending`/`done`/`failed`/`skipped`) against checkpoint IDs, never into the file.

## Workflow

Run the master loop in stage order, one checkpoint at a time:

1. **receive_task** (`receive-observation-intent`): receive the operator's observation intent through `skill-hub`, with geographic scope.
2. **plan** (`plan-source-admission`): select the source mode with `skill-hub` and `multitask-orchestrator` — Bluesky Jetstream, Nostr relays, Mastodon timelines, Lemmy posts, Reddit titles, Hacker News API, or GitHub Events — with its cadence and freshness bar.
3. **set_goal** (`set-observation-goal`): set the measured-cloud goal with `skill-hub` and `request-loopback-resume` for the selected region.
4. **entry_skill** (`enter-hive-mind`): prove the live contract is reachable — explicit truth flags, rolling-window bounds, accepted events per minute, last public observation time, source freshness.
5. **chain** (`admit-source`): admit the source through `skill-common-sense-engineering` (sanity gate) and `session-logs` (history recall). Record authority, transport, live/near-live mode, cadence, freshness, and accepted unique observation rate.
6. **chain** (`measure-conversation`): measure with `usage-watcher` (usage gate) and `skill-auditor` — rolling-window aggregate terms; a word or phrase must recur across at least two distinct observations before it can appear.
7. **fail_closed_or_complete** (`verify-big-picture`): verify the display with `skill-enforcer` and `skill-trust-ledger`. Big Picture and Related Edge must render from confirmed aggregate terms with measured change treatment. If sources are unavailable, the interface must say so — a connecting, degraded, or offline state is honest; a synthetic cloud is not.
8. **recheck — the critic** (`critic-verdict`): the critic verifies the run against the chain's completion criteria with `skill-auditor` and `request-loopback-resume`. It records a verdict with evidence. Completion requires a FULL PLUGIN PROGRESSION to the `complete` terminal state AND an acceptable critic pass: fail-closed is a valid loop terminal but NOT a completion — it routes to retry, and no XP accrues on fail-closed. XP accrues only on an acceptable critic pass.
9. **repeat** (`continue-loop`): loop back through `skill-hub` with open work carried forward.

Checkpoint statuses the runtime expects: `pending`, `done`, `failed`, `skipped`.

## Fail-closed rules

- A successful HTTP response or open stream is not enough to label a source live: it must also have fresh accepted observations and current aggregate terms.
- No synthetic topic fallback, no fabricated throughput, no canned topic dataset on the live state or stream routes.
- The privacy boundary holds: public post bodies are tokenized transiently and not retained; author identifiers, handles, DIDs, sessions, and IPs are never exposed; source records are deduplicated with opaque hashes.
- A region with no current observations says so and offers a deliberate broaden action; it never silently substitutes global sources or displays an empty cloud as success.

## Boundaries

- Measures public conversation only; it never tracks individual people.
- The Local AI assistant is a secondary loopback-only tool: it can discuss visible aggregate topic labels but cannot create, rank, or add topics.
- Do not push commits or merge; this skill admits sources and verifies measurement, it does not ship code.
- Test and packaging steps route through `skill-auditor` and `skill-arbiter-lockdown-admission`.

## Final gate: user acceptance + evidence capture

The critic's pass is necessary but not sufficient — this chain's output is visual. The quest completes on Eddie's visual sign-off with the screenshot captured. No screenshot + no explicit sign-off = no completion, no XP; the chain loops back through skill-hub.
