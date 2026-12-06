---
name: web-intel-source-rights-intake
description: Classify Web Intel source-access, rights, crawler-policy, prompt-cache,
  and support-only provenance before candidate packets influence STARFRAME skills,
  MCP routes, or local tools. Use when source_access_class, rights_context, crawler_policy_segmentation,
  c2pa_support_only, prompt_cache_privacy, or benchmark-import-only evidence needs
  a durable local intake packet.
---

# Web Intel Source Rights Intake

Use this candidate skill when Web Intel findings, crawled sources, OCR/document sources, benchmark indexes, blog archives, or third-party owner packets need a local-only rights/provenance intake before they influence STARFRAME skills, MCP/toolhost routing, local agents, or export decisions.

This skill does not approve runtime adoption. It records what class of source was seen, what rights/crawler boundaries apply, whether C2PA/provenance is only support evidence, and whether prompt-cache/privacy handling is still candidate-only.

## Core workflow

1. Preserve the exact source identity:
   - URL, repo, archive page, blog index, benchmark page, or local packet path,
   - capture `source_access_class` and `rights_context`,
   - record whether the source is public-web, repo-clone, API, local packet, or mixed.
2. Record crawler and cache boundaries:
   - `crawler_policy_segmentation`,
   - `prompt_cache_privacy`,
   - whether the lane is fetch-only, metadata-only, full-content, or local-packet replay.
3. Record provenance limits:
   - `c2pa_support_only`,
   - whether the source offers provenance/support evidence versus acceptance proof,
   - whether benchmark/eval material is `benchmark_import_only`.
4. Fail closed on promotion:
   - no runtime adoption,
   - no public-export promotion,
   - no “official blog said so” authority jump,
   - no rights ambiguity silently ignored.
5. Route the result:
   - `$operator-intent-consistency-gate` for anti-proxy acceptance,
   - `$guardiantrace-provenance` for high-impact local-route or privacy decisions,
   - `$third-party-reference-admission` for repo/source use,
   - `$starframe-adapter-provenance-registry` when the lesson becomes reusable doctrine.

## Required intake fields

- `source_identity`
- `source_access_class`
- `rights_context`
- `crawler_policy_segmentation`
- `prompt_cache_privacy`
- `provenance_class`
- `c2pa_support_only`
- `benchmark_import_only`
- `candidate_only`
- `runtime_adoption_allowed`
- `public_export_allowed`
- `notes`

## Suggested vocabulary

### `source_access_class`

- `public_web_page`
- `public_repo_index`
- `official_blog_archive`
- `local_packet_replay`
- `private_local_artifact`
- `mixed_secondary_summary`

### `rights_context`

- `public_reference_only`
- `crawler_limited`
- `repo_license_review_required`
- `private_local_only`
- `export_restricted`

### `crawler_policy_segmentation`

- `metadata_only_allowed`
- `index_and_excerpt_only`
- `local_packet_only`
- `full_fetch_requires_owner_review`

### `prompt_cache_privacy`

- `no_private_prompt_cache`
- `redacted_prompt_cache_only`
- `candidate_review_required`

### `provenance_class`

- `support_only`
- `candidate_evidence`
- `runtime_proof_forbidden`

## Guardrails

- Do not treat C2PA or similar provenance markers as acceptance truth by themselves.
- Do not treat benchmark mentions, leaderboard wins, or eval writeups as runtime readiness.
- Do not let crawler convenience outrank rights context.
- Do not allow prompt-cache convenience to capture private/adult/local-only material by default.
- Do not promote a source beyond candidate-only when rights, access, or privacy classification is unclear.

## Validation

Run focused validation for this candidate only:

```bash
python3 $CODEX_HOME/skills/.system/skill-creator/scripts/quick_validate.py skill-candidates/web-intel-source-rights-intake
python3 $CODEX_HOME/skills/skill-auditor/scripts/skill_audit.py --skills-root skill-candidates --include-skill web-intel-source-rights-intake --json-out /tmp/web_intel_source_rights_skill_audit.json
python3 scripts/audit_skill_request_neutering.py skill-candidates/web-intel-source-rights-intake --skip-dir .system --json-out /tmp/web_intel_source_rights_request_neutering.json
python3 $CODEX_HOME/skills/skill-auditor/scripts/local_compute_tool_blocker_audit.py --skills-root skill-candidates --include-skill web-intel-source-rights-intake --require-guardiantrace-consensus --json-out /tmp/web_intel_source_rights_local_compute.json
python3 $CODEX_HOME/skills/skill-arbiter-lockdown-admission/scripts/artifact_hygiene_scan.py skill-candidates/web-intel-source-rights-intake --fail-on-found --json-out /tmp/web_intel_source_rights_artifact_hygiene.json
python3 skill-candidates/web-intel-source-rights-intake/scripts/build_source_rights_packet.py --fixture crawler_rights_candidate --output /tmp/web_intel_source_rights_fixture.json
python3 skill-candidates/web-intel-source-rights-intake/scripts/validate_source_rights_packet.py /tmp/web_intel_source_rights_fixture.json --require-candidate-only --require-rights-fields
```

## Companion skills

- `$operator-intent-consistency-gate`
- `$guardiantrace-provenance`
- `$third-party-reference-admission`
- `$starframe-adapter-provenance-registry`
- `$skill-auditor`
- `$skill-arbiter-lockdown-admission`
- `$docs-alignment-lock`
