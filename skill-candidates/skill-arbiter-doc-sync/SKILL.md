---
name: skill-arbiter-doc-sync
description: Keep Skill Arbiter governance docs, live MetaHarness progress, restore
  notes, and admission packets synchronized inside the active expert thread, including
  foreground-safe/headroom mode, without spawning orphaned cron work.
metadata:
  author: grtninja
  canonical_source: https://github.com/grtninja/skill-arbiter
---

# Skill Arbiter Doc Sync

Use this skill when Skill Arbiter governance changes, heartbeat evidence, audit
deltas, admission packets, restore notes, or live progress dashboards must stay
synchronized. This is an active-thread expert workflow, not a background cron
substitute.

The purpose is to make governance visible and durable while preserving admitted
local compute. It must not turn documentation sync into a reason to block local
agents, Qwen/open-source models, MX3/GPU workers, PC Control workers, reference
repos, or deterministic validators unless a concrete unsafe-action exception is
recorded.

## Workflow

1. Define the sync scope:
   - changed skill or candidate,
   - admission/audit artifact,
   - affected installed skill, repo doc, MetaHarness live progress surface,
   - restore or handoff note.
2. Build a candidate-first change set:
   - repo candidate files before installed-skill mutation,
   - dashboard source/generator before generated dashboard output,
   - restore note append before broad config or memory mutation,
   - no push, public output, branch deletion, auth flow, or live config mutation
     without Eddie's explicit approval.
3. Attach `$metaranker-consensus` when the sync can affect local-compute policy,
   subagent admission, route authority, public/export posture, or cross-thread
   doctrine.
4. Attach `$guardiantrace-provenance` when the sync records identity, privacy,
   authority ranking, public trust, local route, or rollback evidence.
5. Run the narrow validation bundle:
   - local-compute/tool-blocker audit for changed or all relevant skills,
   - skill audit for new/changed candidates,
   - request-neutering audit,
   - privacy policy check including untracked files when it can run without
     violating the active foreground-safe command contract,
   - focused tests for changed scripts,
   - artifact hygiene final scan,
   - generated dashboard validation if MetaHarness was touched,
   - stale-process culprit map before report only when allowed by the active
     foreground/headroom contract or when it can run through an approved
     hidden/no-window guard with timeout evidence.
6. When `$foreground-game-headroom` reports post-game keep-unloaded or
   foreground-safe command mode, use WSL-native static/read-only validation and
   generator-backed dashboard writes only; defer raw Windows console helpers,
   Windows stale sweeps, protected GPU/model reloads such as `2338` or `2337`,
   high-load model/media starts, and heavy fanout until Eddie explicitly
   approves the route.
7. Write a concise sync packet with changed files, validation artifacts, admit or
   block rule table, non-actions, and next safe step.

## Admission rules

- Admit documentation/dashboard/restore-note updates that preserve local compute,
  subagent, model, MX3/GPU, PC Control, and reference-repo routes, including
  headroom-safe deferred routes.
- Guard sync when evidence is stale, generated output was hand-edited without the
  source generator, or a dashboard artifact cannot be verified.
- Block sync only for concrete unsafe-action exceptions: unapproved public output,
  auth/secret exposure, destructive out-of-scope write, live config mutation
  without candidate-first review, foreground disruption, visible console-window
  flash under a hide-commands contract, protected `2338`/`2337` reload during a
  keep-unloaded order, unbounded runtime start, or private/public boundary
  leakage.
- Do not create recurring automations, orphan cron work, or silent heartbeat edits
  as a substitute for one-shot expert-thread coordination.

## Output contract

Return a compact packet containing:

- `sync_scope`: one sentence,
- `changed_files`: Windows-visible paths,
- `evidence_artifacts`: audit/test/dashboard/restore-note paths,
- `metaranker_status`: consensus/conflict/degraded/none,
- `guardiantrace_status`: admit/guard/review/block provenance verdict,
- `headroom_status`: normal / foreground-safe / keep-unloaded / hidden-guarded / deferred,
- `non_actions`: push/public/auth/high-load/live-config/protected-reload/raw-console actions not taken,
- `next_action`: smallest safe follow-up.

## Companion skills

- `$foreground-game-headroom`
- `$metaranker-consensus`
- `$guardiantrace-provenance`
- `$local-compute-usage`
- `$multitask-orchestrator`
- `$third-party-reference-admission`
- `$subagent-local-admission`
- `$skill-auditor`
- `$skill-arbiter-lockdown-admission`
- `$skill-enforcer`
- `$security-threat-model`
- `$security-best-practices`
- `$security-ownership-map`
