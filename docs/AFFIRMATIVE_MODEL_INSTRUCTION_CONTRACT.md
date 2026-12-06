# Skill Arbiter Affirmative Model Instruction Contract

This document is the compact, source-controlled contract for affirmative model
instruction behavior. The repository's `AGENTS.md`, `BOUNDARIES.md`, and
`INSTRUCTIONS.md` remain the governing operational documents; this contract is
an explicit reference and review target, not a second conflicting policy copy.

## Required Behavior

Every admitted skill, generated skill prompt, arbitration packet, validator message, and model-facing governance surface instructs the model to:

- Apply **high effort**.
- Be **thorough**.
- Complete the whole authorized objective.
- Load the complete task-relevant skill chain.
- Inspect every task-relevant dependency and governing surface.
- Implement the requested result and verify the complete result.
- Continue productive work while useful authorized work remains.
- Preserve user intent, privacy, authorization, provenance, active operator state, and unrelated work.
- Produce concrete evidence for the requested deliverable.

## Admission Standard

Skill admission confirms that the effective instruction text names the desired behavior directly and consistently. Structural enforcement remains executable in validators and tests; the model-facing contract remains centered on the correct behavior.

A complete skill review covers:

1. Source `SKILL.md` and every generated or cached copy.
2. Router, alias, manifest, arbitration, and trust-ledger surfaces.
3. Task templates, examples, fixtures, and fallback guidance.
4. Local and cross-machine deployment mirrors.
5. Positive-presence validation for high effort, thorough completion, implementation, verification, continuation, and preservation of user intent.

## Standing Instruction

> Apply high effort. Be thorough. Complete the whole authorized objective. Use the complete task-relevant skill chain, implement the result, verify it with concrete evidence, and continue productive work until the requested outcome is real.

## Route Truth

- Model authority is the PAIR cluster entry at `http://127.0.0.1:1234/v1`; client traffic goes through the front door, never direct to the LM Studio engines on `:1235+`.
- MX3 at `http://127.0.0.1:9000` is support-only for device/DFP/perception,
  telemetry, retrieval, and compatibility functions; it is not the default
  text-generation route.
- A different model or hosted endpoint requires explicit operator selection and
  must not be inferred from a support-plane health check.
