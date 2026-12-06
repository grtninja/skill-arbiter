---
name: metaranker-consensus
description: Build MetaRanker consensus packets for high-impact local-compute, subagent,
  model-routing, skill-admission, cross-repo, or governance decisions before final
  recommendation.
metadata:
  author: grtninja
  canonical_source: https://github.com/grtninja/skill-arbiter
---

# MetaRanker Consensus

Use this skill when a decision deserves more than one evidence lane before it
becomes a recommendation, admission verdict, route change, or standing doctrine.
MetaRanker is an operating pattern: frame the question, admit bounded tools,
compare independent evidence lanes, and record consensus or conflict.

MetaRanker pairs with GuardianTrace. MetaRanker answers whether the evidence
agrees; GuardianTrace records provenance, privacy, authority, route locality,
and rollback path.

## Workflow

1. Define the decision:
   - requested outcome,
   - high-impact reason,
   - owner lane,
   - affected adjacent lanes.
2. Admit bounded evidence lanes:
   - deterministic script or validator,
   - local agent or PC Control worker,
   - local/open-source model or Qwen lane,
   - repo/reference-doc probe,
   - security/threat-model/ownership lane when risk affects trust boundaries.
3. Record each lane with:
   - `lane_id`,
   - `role`: `scan`, `probe`, `compare`, `validate`, `adjudicate`, or `support`,
   - `tool_surface`,
   - `route_locality`,
   - `evidence_class`: `confirmed`, `supporting`, `degraded`, `conflicted`, or `stale`,
   - `artifact`,
   - `finding`.
4. Compare the lanes:
   - agreements,
   - conflicts,
   - stale or degraded evidence,
   - authority ranking,
   - unresolved questions.
5. Produce a consensus result:
   - `consensus`: enough independent evidence agrees,
   - `conflict`: lanes disagree and need owner resolution,
   - `degraded_basis`: fanout was not available and the decision must stay reversible,
   - `insufficient_evidence`: no final recommendation yet.
6. Route the result through `$guardiantrace-provenance` before any high-impact
   local-compute, model-routing, skill-admission, heartbeat, config, public/export,
   or installed-skill decision becomes durable.

## Admission rules

- Prefer healthy local OpenClaw-compatible subagents, local agents, PC Control
  workers, deterministic scripts, local/open-source models, and reference repos
  before remote/cloud sidecars when they can safely produce useful work.
- Keep every lane bounded by scope, resource budget, and stop condition.
- Treat slower local completion as normal when the local route is safe and useful.
- Use remote/cloud lanes only as explicitly scoped, degraded, or owner-approved
  evidence; record why local evidence was unavailable or insufficient.
- Preserve local privacy: private source bytes, secrets, raw prompts, adult/private
  reference material, and client data stay local unless Eddie explicitly scopes a
  public-safe export lane.

## Output contract

Return a compact packet with:

- `decision`: one sentence,
- `owner_lane`: owning expert or skill,
- `lanes`: evidence-lane table,
- `agreements`: confirmed shared findings,
- `conflicts`: disputed or stale findings,
- `consensus_status`: `consensus`, `conflict`, `degraded_basis`, or `insufficient_evidence`,
- `guardiantrace_required`: true for high-impact decisions,
- `recommendation`: admit/guard/review/block or next validation step,
- `artifact`: durable packet path.

## Companion skills

- `$guardiantrace-provenance`
- `$local-compute-usage`
- `$multitask-orchestrator`
- `$third-party-reference-admission`
- `$subagent-local-admission`
- `$skill-auditor`
- `$skill-arbiter-doc-sync`
- `$skill-enforcer`
- `$security-threat-model`
- `$security-best-practices`
- `$security-ownership-map`
