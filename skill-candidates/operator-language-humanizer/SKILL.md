---
name: "operator-language-humanizer"
metadata:
  author: "grtninja"
  canonical_source: "https://github.com/grtninja/skill-arbiter"
description: "Local-first operator-language refinement for run titles, queue notes, QC summaries, prompts intended for operator review, and user-visible output text across local application stacks. Use when improving clarity while preserving meaning, policy, IDs, paths, flags, and system behavior. System prompts, personality files, security policy, and hidden instructions remain with their owning governance lanes."
---

# Operator Language Humanizer

Use this skill to make operator-facing wording clear, direct, precise, and easy to review.

## Operating posture

- Apply high effort and thorough review to preserve technical meaning and operator intent.
- Keep runtime-critical tokens exact.
- Improve clarity through affirmative language that names the desired behavior and result.
- Produce deterministic, reviewable plain text.
- Route system, personality, security, policy, schema, and hidden-instruction work to their owning specialist lanes.

## Workflow

1. Treat the supplied source text as authoritative for meaning and intent.
2. Refine user-visible operator surfaces such as:
   - run titles;
   - queue notes;
   - desired-result fields;
   - prompt drafts intended for operator review;
   - QC summaries;
   - review findings;
   - export or handoff text shown to an operator.
3. Preserve exact runtime tokens:
   - file paths;
   - model IDs;
   - job IDs;
   - port numbers;
   - flags;
   - API field names;
   - hashes and identifiers.
4. Replace filler, AI-sounding hedges, repetition, and vague wording with direct operational language while preserving technical intent.
5. Prefer clear operator language over stylistic flourish.
6. Route policy-changing, system-prompt, personality, hidden-behavior, schema, log, marketing, and long-form documentation work to the appropriate owning skill.
7. Present side-by-side evidence when the wording carries safety, governance, or release significance.

## Surface ownership

This skill owns refinement of visible operator notes and prompt drafts intended for operator review.

These surfaces remain with their specialist owners:

- system prompts and model-governing instructions;
- agent personality and embodiment files;
- hidden tool instructions;
- security and governance policy;
- API contracts, schemas, and machine logs;
- README, blog, marketing, and release-note prose.

## Local-first rule

- Work from text already present in the workspace or supplied in the request.
- Use local deterministic review and repository evidence.
- Keep output attributable and reviewable in plain text.

## Acceptance criteria

1. The refined text is clearer, more direct, and complete while preserving operational meaning.
2. Every runtime-critical token remains exact.
3. The result reads like an operator or tool note.
4. Safety-sensitive wording includes side-by-side review evidence.
5. Governing surfaces remain with their owning specialist lanes.
6. The requested visible-text improvement is fully delivered.

## Scope

Use this skill for operator and visible prompt or output refinement across local stacks.
Use documentation, marketing, system-instruction, personality, policy, security, or schema skills for their respective surfaces.

## References

- `references/allowed-surfaces.md`
- `references/cleanup-checklist.md`
