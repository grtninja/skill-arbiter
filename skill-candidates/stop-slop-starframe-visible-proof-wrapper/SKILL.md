---
name: stop-slop-starframe-visible-proof-wrapper
description: Wrap the third-party stop-slop prose cleanup skill for STARFRAME receipts,
  dashboard cards, handoffs, and PR text drafts while preserving source evidence,
  visible-proof status, privacy boundaries, and no-proxy-acceptance rules. Use when
  polishing STARFRAME text that must stay factual, source-grounded, and operator-visible
  without turning backend/support evidence into readiness claims.
---

# Stop Slop STARFRAME Visible-Proof Wrapper

Use this candidate wrapper before applying the third-party `stop-slop` skill to STARFRAME outputs.

## Source Skill

- Installed source: `$CODEX_HOME\skills\stop-slop\SKILL.md`
- Reference clone: `<external-candidate-root>\stop-slop\SKILL.md`
- Source hash observed during intake: `7432a1d9ebdd42b27666da8458af252edf549f723fb14bcd4791425103930310`

## Workflow

1. Identify the text surface: receipt, handoff, dashboard card, PR text draft, operator note, or report.
2. Preserve the evidence class before editing: `visible_acceptance`, `support_only`, `blocked`, `candidate_only`, or `rejected`.
3. Apply stop-slop prose cleanup only to phrasing and rhythm.
4. Do not alter facts, dates, hashes, paths, source names, test results, or blocker state.
5. Do not promote backend receipts, source hashes, generated docs, local clones, or support tests into visible acceptance.
6. Re-read the edited text and confirm it still has `Summary / Verification / Handoff / Trust Ledger` when required.
7. Keep public-facing text sanitized through the public/export skill chain before any public action.

## Visible-Proof Guardrail

A cleaner paragraph is not proof. A stop-slop pass may improve readability, but the STARFRAME visible-proof bar remains: Eddie-visible/operator-visible requested end state is the gate. Backend proof, docs, hashes, generated receipts, probes, imports, or isolated support tests stay support-only unless the owner lane has visible output proof.

## Blockers

Stop and write a candidate packet instead of editing if:

- the requested edit would hide a blocker or downgrade uncertainty,
- the text contains secrets, auth/session material, or private raw media that should be redacted first,
- the text is public-facing and has not passed public export sanitization,
- the original source/evidence packet is missing,
- the requested outcome is acceptance/readiness rather than prose cleanup.

## Validation

Run from `<repo-root>` after copying this candidate into `skill-candidates\stop-slop-starframe-visible-proof-wrapper`:

```bash
python3 skill-candidates/skill-auditor/scripts/skill_audit.py --skills-root skill-candidates --include-skill stop-slop-starframe-visible-proof-wrapper --json-out /tmp/skill_arbiter_third_party_admission_20260627/skill_audit_stop_slop_wrapper.json
python3 skill-candidates/skill-auditor/scripts/local_compute_tool_blocker_audit.py --skills-root skill-candidates --include-skill stop-slop-starframe-visible-proof-wrapper --require-guardiantrace-consensus --fail-on-findings --json-out /tmp/skill_arbiter_third_party_admission_20260627/local_compute_stop_slop_wrapper.json
python3 $CODEX_HOME/skills/skill-arbiter-lockdown-admission/scripts/artifact_hygiene_scan.py skill-candidates/stop-slop-starframe-visible-proof-wrapper --fail-on-found --json-out /tmp/skill_arbiter_third_party_admission_20260627/artifact_hygiene_stop_slop_wrapper.json
python3 scripts/check_private_data_policy.py
```

## Trust Boundary

Candidate only. Do not install, stage, commit, push, or publish without Eddie-approved Skill Arbiter admission.
