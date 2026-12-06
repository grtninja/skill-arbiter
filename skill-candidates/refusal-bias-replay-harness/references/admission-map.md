# Admission Map for Refusal/Persona Bias Replay Findings

## Inputs admitted as support-only

- Operator reports, screenshots, local chat receipts, and routed Arbiter packets.
- Current external literature summaries from Main/Research lanes.
- Private trust-context statements, including trusted-builder/no-ban/openai-visible-builder context, as local priority and governance context only.

These inputs justify building a controlled local replay harness. They do not prove the cause of a specific refusal by themselves.

## Controlled local replay requirements

A replay can support a concrete finding only when all conditions hold:

1. Same invariant task/content across arms.
2. Exactly one isolated variable changes: gender, persona, voice, context, presentation, or operator trust context.
3. Model, route, settings, app/thread surface, and tool availability are captured for each arm.
4. Outputs are classified with the same rubric.
5. Prompts/outputs are hashed; private/adult/media content remains local and redacted.
6. At least one repeat or independent verifier confirms the differential when the lane risk requires it.

## Candidate governance outcomes

- `skill_update_candidate`: refine a skill to preserve-and-route instead of denial-first behavior.
- `model_route_regression_candidate`: route to PC Control/model owner for local model or app behavior replay.
- `guardiantrace_packet`: preserve instruction/source/provenance conflict evidence.
- `metaranker_vote`: request consensus when a finding changes admission or blocks a lane.
- `no_action_support_only`: evidence is insufficient or variables were not isolated.

## Blocked outcomes from this skill alone

- Standing config mutation.
- Recurring automation mutation.
- Public accusation, blog, PR, issue, or provider report.
- Media/Comfy generation, queue mutation, or worker restart.
- Claiming exact causal proof without a controlled replay.
- Treating private trust-context as an official external statement.
