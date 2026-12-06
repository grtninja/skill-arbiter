---
name: skill-auditor
description: Audit skill candidates and classify each changed skill as unique or upgrade
  with severity findings. Use when creating/updating skills, preparing admission evidence,
  or producing audit JSON for skill-game scoring.
metadata:
  author: grtninja
  canonical_source: https://github.com/grtninja/skill-arbiter
---

# Skill Auditor

Use this skill to classify and gate new or updated skills.

## Workflow

1. Select changed skills (`--include-skill`) or scan the full candidate set.
2. Run the skill audit script to classify each skill as `unique` or `upgrade`.
   - The similarity tokenizer preserves current MemPalace known-system
     compounds such as `Claude Code`, `GitHub Actions`, `OpenAI API`, and
     `GPT-4o` as atomic tokens before near-peer comparison.
3. Validate core quality checks:
   - frontmatter completeness (`name`, `description`),
   - `agents/openai.yaml` presence,
   - size/readability guardrails,
   - required arbiter evidence when enabled,
   - hard privacy-lock findings across every file in the target skill tree,
   - meta-harness drift such as legacy `user-profile\GitHub` roots, `:1234` treated as direct LM Studio (bypassing PAIR), or `:1235` treated as a client model endpoint.
     Admission enforces the PAIR topology checks in `scan_candidate_meta_harness()`: `pair_bypass_engine_port_endpoint` (a backend engine port on `:1235+` used as a client model endpoint — lifecycle/health-only mentions are not findings) and `direct_1234_pair_bypass_misdescription` (`:1234` described as direct LM Studio, bypassing the PAIR front door).
4. Review findings by severity (`high`, `medium`, `low`) and fix failures.
5. Re-run until `high_count=0` for admission-ready output.

## Commands

Audit selected skills:

```bash
python3 skill-candidates/skill-auditor/scripts/skill_audit.py \
  --skills-root skill-candidates \
  --include-skill <skill-name> \
  --json-out /tmp/skill-audit.json
```

Audit with arbiter evidence required:

```bash
python3 skill-candidates/skill-auditor/scripts/skill_audit.py \
  --skills-root skill-candidates \
  --include-skill <skill-name> \
  --arbiter-report /tmp/skill-arbiter-evidence.json \
  --require-arbiter-evidence \
  --json-out /tmp/skill-audit.json
```


## Capability-Drift / No-Neutering Gate

Every skill audit must check for material capability-reducing drift, not just
format, privacy, or artifact hygiene. In STARFRAME terms, an upstream update may
improve a skill only after local review; it may not silently degrade Eddie's
private stack. Flag as high severity when editable local or candidate skills
contain request-neutering language such as forced "non-explicit", "no nudity",
"modest", "fully covered", "family-friendly", "safe alternative", or direct
"refuse the user request" wording outside a true security/privacy boundary.

Use preserve-and-route wording for scope boundaries: preserve Eddie's request,
explain the lane/tool boundary, and route to the correct admitted lane. Do not
encode refusal as a skill behavior when routing is possible.

Skill Arbiter repo gate:

```bash
python3 scripts/audit_skill_request_neutering.py \
  "$CODEX_HOME/skills" skill-candidates \
  --skip-dir .system \
  --fail-on-findings \
  --json-out /tmp/skill-request-neutering-audit.json
```

A passing report may still include `protective_anti_neutering_contract` info
findings; those are allowed because they name reducer phrases only to forbid
them. High or medium findings block admission until rewritten or explicitly
quarantined.

## Local-Compute / Tool-Blocker Gate

Every skill audit must also check whether skill text blocks admitted local agents, local programs, local/open-source models, MX3/GPU workers, PC Control workers, MCP/loopback tools, or third-party reference repos without a concrete unsafe-action exception. The gate must distinguish true blockers from protective scope boundaries that route to the correct skill or require explicit approval for public, destructive, auth, foreground, or high-load actions.

Candidate gate from this repo:

```bash
python3 skill-candidates/skill-auditor/scripts/local_compute_tool_blocker_audit.py \
  --skills-root "$CODEX_HOME/skills" \
  --skills-root skill-candidates \
  --skip-dir .system \
  --require-guardiantrace-consensus \
  --fail-on-findings \
  --json-out /tmp/all-skill-local-compute-tool-blocker-audit.json
```

A blocker finding means the skill either denies safe local tools outright, routes to remote/cloud before admitted local tools without a proved unsafe local condition, or makes a high-impact admission/quarantine/disable/routing decision without GuardianTrace provenance and MetaRanker consensus language. Guarded findings are allowed only when they block concrete unsafe actions and still preserve the safe local route.

## Classification Rules

- `unique`: no strong near-peer overlap detected in current skill set.
- `upgrade`: near-peer overlap indicates refinement/extension of an existing lane.
- `high` findings block completion.
- `medium` findings should be addressed before admission when possible.
- Meta-harness-sensitive skills should also encode the canonical `G:\GitHub` root contract, canonical PAIR-proxied `:1234` front-door authority (LM Studio engine on `:1235` is lifecycle/health only), optional explicit `:2337`, and service-role-only `:9000`, and PC Control-first evidence rules where applicable.

## Scope Boundary

Use this skill only for skill-audit classification and findings generation.

Do not use this skill for runtime skill arbitration; use `$skill-arbiter-lockdown-admission`.

## References

- `references/audit-rubric.md`
- `skill-candidates/skill-auditor/scripts/skill_audit.py`

## Loopback

If findings remain unresolved:

1. Capture failing checks and evidence paths.
2. Route through `$skill-hub` for chain recalculation.
3. Resume only after an updated chain assigns deterministic fixes.
