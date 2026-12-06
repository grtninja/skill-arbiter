# Skill Progression and Leveling

This file tracks maturity levels for long-lived core skills.

## Level rubric

1. Level 1: functional baseline
2. Level 2: explicit boundary and fail-closed behavior
3. Level 3: reproducible evidence contract
4. Level 4: multi-mode operation
5. Level 5: integrated into the default system chain
6. Level 6+: stable policy anchor with repeated validation
7. Level 8+: cross-repo or operator-critical hub

## Agent progression

The skill game now also represents cumulative agent progression.

1. Skills earn quest XP when they help complete governed quests.
2. Quest completion also grants cumulative agent XP.
3. A high-level agent is the aggregate result of repeated successful multi-skill quests, not a separate handcrafted badge.
4. Agent rank is derived from cumulative XP and streak quality:
5. `baseline` -> `functional` -> `multi_lane` -> `system_anchor` -> `operator_critical` -> `legendary`

## Current core levels

| Skill | Level | Notes |
| --- | --- | --- |
| `skill-arbiter` | 9 | Evolved from churn moderation into a live NullClaw host security app with self-governance, loopback API, and guarded response. |
| `skill-hub` | 8 | Primary routing hub with loopback and lane policy controls. |
| `skill-installer-plus` | 8 | Admission planning and ledger feedback loop proven at catalog scale. |
| `code-gap-sweeping` | 7 | Cross-repo deterministic implementation-gap discovery. |
| `local-compute-usage` | 7 | Local-first routing and GPU throughput evidence contract with inventory/profile-based split sweeps and public-shape topology handling. |
| `request-loopback-resume` | 7 | Interruption-safe lane state model with strict resume contract. |
| `skill-cold-start-warm-path-optimizer` | 7 | Cold/warm analysis and prewarm policy. |
| `skill-cost-credit-governor` | 7 | Policy-grade spend and chatter control. |
| `skills-cross-repo-radar` | 7 | Bounded recent-work evidence now feeds live NullClaw prioritization. |
| `usage-watcher` | 7 | Deterministic usage analysis and mode selection. |
| `docs-alignment-lock` | 6 | Lockstep policy/doc sync with public-shape enforcement. |
| `safe-mass-index-core` | 6 | Low-churn large-repo discovery lane. |
| `skill-auditor` | 6 | Deterministic skill classification and findings gate. |
| `skill-enforcer` | 6 | Cross-repo policy alignment gate. |
| `skills-third-party-intake` | 6 | Curated-source intake tied to supply-chain blocker logic and live host governance. |
| `skill-arbiter-lockdown-admission` | 5 | Priority-chain slot 13 (`references/default-skill-system.md`); `scripts/artifact_hygiene_scan.py`, `references/admission-checklist.md`; `scripts/arbitrate_skills.py --personal-lockdown`; admission authority in AGENTS.md §9. |
| `skill-common-sense-engineering` | 5 | Priority-chain slot 5 and baseline chain (`references/default-skill-system.md`, AGENTS.md §7); `references/common-sense-checklist.md`; cited by `scripts/skill_game.py`, `scripts/skill_chain_audit.py`, chain/quest tests. |
| `skill-trust-ledger` | 5 | Priority-chain slot 9 (`references/default-skill-system.md`); `scripts/trust_ledger.py` with record/ingest-arbiter/report modes; `references/ledger-workflow.md` + `references/scoring-contract.md`; wired into `skill_arbiter/collaboration.py`; covered by nullclaw/public-readiness tests. |
| `skills-discovery-curation` | 5 | Workspace skill curation now combines cross-repo radar with recent Codex workstream evidence. |
| `starframe-managed-plugin-admission` | 5 | Baseline chain step 14 (`references/default-skill-system.md`); `scripts/validate_managed_plugin_overlays.py`; `references/overlay-registry.json` + `references/evidence-contract.json`; source-hash-bound overlay routing. |
| `gh-issues` | 4 | Segmented issue-to-PR orchestration with review handling, cron/watch modes, and clearer routing boundaries. |
| `operator-intent-consistency-gate` | 4 | `scripts/build_gate_packet.py` + `validate_gate_packet.py` with 5 fixtures and `--fail-on-proxy`; multi-mode gates (media continuation, transport timeout, web-intel governance, local-models routing, robotics/companion memory); covered by `tests/test_pr20_*`; router mandatory core path. |
| `starframe-local-skill-alias-governance` | 4 | `scripts/validate_local_skill_aliases.py` + runtime `skill_arbiter/local_skill_aliases.py`; `tests/test_local_skill_aliases.py`; `references/local-skill-alias-registry.json` source-hash registry; candidate-first and post-apply validation modes; fail-closed on unregistered duplicates. |
| `starframe-upstream-skill-metadata-compatibility` | 4 | `scripts/validate_skill_metadata_compatibility.py` + `scripts/reconcile_plugin_validator_compatibility.py`; `references/compatibility-profiles.json`; gstack-profile and managed-plugin-cache validation modes; fail-closed on unknown keys, type drift, and source-hash mismatch. |
| `000-starframe-skill-router` | 2 | Chain entry point for STARFRAME work; explicit guardrails with fail-closed missing-skill handling (record a real gap only when exact path and live evidence both fail); SKILL.md + catalog entry only, no scripts or tests. |
| `cybertron-fabric-host-ops` | 2 | Explicit scope boundary and fail-closed guardrails; 4 JSON-report scripts + 4 references with documented canonical commands; no tests yet, so L3 is pending test coverage. |
| `starframe-skill-chain` | 2 | Installed wrapper outside the repo (`~/workspace/skills/starframe-skill-chain/`): SKILL.md + `references/port-map.md` pointer to the repo-owned contract + `references/chain-baseline.md`; explicit private-boundary, stale-data, and source-precedence rules; no scripts or tests. |
| `avatar-runtime-chat-route-alignment` | 1 | Functional baseline for runtime chat-route, voice fallback, and bridge alignment. |
| `avatarcore-bridge-event-queue` | 1 | Functional baseline for AvatarCore bridge sessions and paired event queues. |
| `avatarcore-desktop-acceptance` | 1 | Specialized AvatarCore workstation launch-acceptance baseline. |
| `cross-app-queue-backpressure-governance` | 1 | Functional baseline for queue ownership, backpressure, and heavy-lane mutual exclusion across local apps. |
| `cross-repo-open-diff-reconciliation` | 1 | Functional baseline for multi-repo release/docs/tests/startup gap reconciliation. |
| `dataset-provenance-manifest-governance` | 1 | Functional baseline for local dataset lineage, manifests, and merged training-export governance. |
| `distributed-voice-plane-governance` | 1 | Functional baseline for ASR/TTS ownership and local-first speech-plane governance. |
| `endpoint-admission-voice-actions` | 1 | Functional baseline for admitting edge voice endpoints with explicit role and action limits. |
| `local-trace-evidence-correlation` | 1 | Functional baseline for correlating STARFRAME telemetry and trace hops across local repos. |
| `media-staging-prompthead-ops` | 1 | Functional baseline for Media Workbench staging, prompt-head ordering, and resume-safe operator flow. |
| `media-workbench-indexing-governance` | 1 | Functional baseline for metadata-only indexing policy, opt-in derived indexing, and local catalog governance. |
| `media-workbench-worker-contracts` | 1 | Repo-owned worker, queue/work-item lifecycle, and desktop-to-worker contract baseline. |
| `meta-harness-app-order-bootstrap` | 1 | Functional baseline for startup ordering, health proof, and app-order bootstrap under the meta-harness contract. |
| `meta-harness-four-app-alignment` | 1 | Functional baseline for cross-app authority, continuity, and repo-root alignment. |
| `qwen-training-campaign-ops` | 1 | Functional baseline for named campaign catalogs, dependency-aware queue expansion, and restart-safe continuation on `9041`. |
| `qwen-training-dataset-factory` | 1 | Functional baseline for dataset export, enrichment, distillation, weighting, and validation. |
| `shockwave-dashboard-ops` | 1 | Functional baseline for dashboard/router startup, authority, and bridge operations. |
| `shockwave-operator-handoff` | 1 | Startup-to-dashboard operator handoff baseline for Shockwave. |
| `shockwave-voice-command-governance` | 1 | Functional baseline for Shockwave parser-order, surface-parity, and source-aware voice governance. |
| `skillhub-marketplace-sync` | 1 | Functional baseline for SkillHub shortlist refresh, source-ledger sync, and bounded promotion decisions. |
| `skillhub-source-reputation-watch` | 1 | Functional baseline for SkillHub source posture, mismatch tracking, and promotion-blocker review. |
| `skillhub-trend-radar` | 1 | Functional baseline for bounded SkillHub trend monitoring and rewrite watchlist refresh. |
| `vrm-sandbox-startup-acceptance` | 1 | Functional baseline for VRM Sandbox launch preflight and acceptance proof. |

## Level-up evidence

To level up a skill, capture all applicable evidence:

1. passing privacy/public-shape gate
2. passing self-governance scan
3. updated tests
4. updated docs in lockstep
5. updated generated references where applicable
