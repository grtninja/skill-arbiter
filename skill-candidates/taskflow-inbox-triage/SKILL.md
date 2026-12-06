---
name: taskflow-inbox-triage
description: Triage inbox/backlog items into durable STARFRAME TaskFlow lanes with
  source evidence, owner waits, and implementation-first routing.
metadata:
  author: grtninja
  canonical_source: https://github.com/grtninja/skill-arbiter
  third_party_reference: OpenClaw public-shape rewrite; local reference path redacted
---

# TaskFlow Inbox Triage

Use this skill when the active problem is not one file but a backlog of requests, chat-history items, workstream notes, PR leftovers, or repo issues that must be sorted into executable local work.

This is a STARFRAME local rewrite of the upstream TaskFlow inbox triage example. It replaces generic inbox routing with Eddie's private-stack evidence surfaces and implementation-first contract.

## Inputs

- Recent Codex/chat history and pinned thread evidence when explicitly scoped.
- `<CODEX_WORKSTREAM_ROOT>` ledgers and checkpoint files.
- Private repo PR/issue/check state through GitHub connector or hidden `gh`.
- Local checkout dirty counts and branch backlog counts.
- Skill Arbiter intake/admission reports.

## Routing buckets

- `implement_now`: requested capability is clear and local evidence is enough to code.
- `validate_when_authorized`: implementation exists but needs stack/model/app bring-up or visible operator proof.
- `needs_evidence`: the request is real but source/proof path is not yet sufficient.
- `waiting_on_eddie`: merge, bring-up, public action, destructive cleanup, or explicit human decision required.
- `already_implemented`: only with exact current-main proof; do not guess stale.

## Workflow

1. Build one TaskFlow for the triage batch.
2. Preserve each item with source path, timestamp when available, repo/surface, and exact requested outcome.
3. Assign each item to one routing bucket plus one next action.
4. Prefer actual implementation lanes before PR packaging.
5. Do not arbitrarily mark an item stale. Only Eddie can remove a request, or exact proof can show current main already implements it.
6. Emit a compact backlog ledger and update the heartbeat with counts.

## Acceptance evidence

- Count of items reviewed, routed, implemented, waiting, and blocked.
- Path to the ledger or flow state.
- Open PR diff count, local checkout dirty count, and unfinished backlog count at checkpoint.
- Next `ZZ. ALWAYS RECHECK THE OPEN WORK AND LOOK FOR MORE TO DO` action.

## Guardrails

- Keep private chat and repo details local unless Eddie explicitly scopes export.
- Do not start visible Windows shells.
- Do not create PRs as a substitute for capability implementation.
