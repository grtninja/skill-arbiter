---
name: media-learning-feedback-loop
description: Convert media generation keepers, rejects, QC notes, operator steering,
  contact sheets, clips, and generated visual/audio artifacts into STARFRAME learning
  records. Use when image/video output should improve future prompts, adapters, QC
  gates, AvatarCore/MetaHuman targets, VRM/robot embodiment, voice/lip-sync timing,
  local production review, physical print/display review, or cross-project agent planning
  without mutating live media runtimes.
---

# Media Learning Feedback Loop

Use this skill when media generation output is evidence for learning, not just a finished artifact. The goal is to preserve what the output teaches across STARFRAME without letting model text, hashes, or a pretty still bypass visible operator acceptance.

## Core Rule

Treat generated images, videos, contact sheets, clips, and audio/visual review notes as feedback instruments. Keepers can become downstream candidates only through local admission gates. Rejects are negative examples or quarantine records only; never promote rejects as positive training data or proof of success.

This skill itself is admitted and installed. The learning records and downstream promotions it produces remain candidate-scoped until their owning admission gates pass; installation of this skill does not itself authorize Comfy queue changes, workflow edits, model route changes, recurring automations, standing config changes, public export, training, or GPU/runtime starts.

## Intake Workflow

1. Capture the media evidence:
   - sanitized output id or local catalog id,
   - source reference class: `approved_real_ref|generated_anchor|generated_keeper|support_ref|reject_example|dataset_adapter_candidate|other`,
   - output type: `image|video|contact_sheet|clip|audio_visual_pair|print_review|other`,
   - prompt/workflow/lane id when available,
   - output hash when available,
   - keeper/reject/operator note source,
   - source-lock or target identity requirement,
   - privacy class and local-only boundary.
2. Classify the learning signal:
   - `keeper_positive_candidate`: strong output that may support future prompts or references after visible gates.
   - `reject_negative_example`: failed output that teaches avoidance, repair, or evaluator criteria.
   - `qc_gap`: specific identity, anatomy, continuity, motion, scale, lighting, emotion, camera, or artifact defect.
   - `operator_acceptance_signal`: Eddie/operator-visible acceptance, rejection, or ranked preference.
   - `workflow_route_signal`: route, worker, adapter, model, or queue behavior lesson.
   - `downstream_target_signal`: AvatarCore, MetaHuman, VRM, robot embodiment, garment, voice/lip-sync, print/display, or planning lesson.
   - `private_real_reference_support_signal`: approved real-reference support for sequence grammar, pose progression, camera, closeness, engagement affect, body-contact continuity, or story QC without replacing the generated anchor.
3. Convert the signal into the right record:
   - `$media-output-anchor-qc` for grading and prompt repair.
   - `$starframe-adapter-provenance-registry` for adapter, negative-example, QC, trust-ledger, or skill-candidate records.
   - `$dataset-provenance-manifest-governance` for any future training/dataset candidate.
   - owning domain skill for AvatarCore, PennyVoiceLab, PC Control, MetaHarness, or Media Workbench follow-up.
4. Preserve boundaries before handoff:
   - reject records remain negative examples,
   - approved outputs remain `support_positive` until visible operator proof and downstream gates pass,
   - downstream use is explicitly false until the owning local gate admits it,
   - private artifacts stay local and are represented by sanitized ids or local workstream receipts in cross-agent summaries.

## Learning Dimensions

Record the dimensions that actually changed future work:

| Dimension | What to preserve |
| --- | --- |
| QC | prompt fidelity, visible proof, artifacts, output class, repair notes |
| Identity | same target individual, source lock, face/body invariants |
| Anatomy | proportions, hands, contact, depth, occlusion, body continuity |
| Continuity | consistency across stills, clips, sequences, outfits, scenes |
| Motion | temporal artifacts, blur, action readability, body mechanics |
| Scale | camera distance, physical proportion, set/object scale |
| Lighting | light direction, realism, scene consistency, render style |
| Emotion | expression, tone, performance beat, dialogue context |
| Camera language | POV, lens distance, framing, guided progression |
| Operator acceptance | Eddie-visible keeper/reject/rank/comment, not model self-approval |
| AvatarCore/MetaHuman | visual target, body/garment/animation lesson, editor/runtime proof gap |
| VRM/robot embodiment | donor fit, body constraints, mechanical/embodiment target lesson |
| Voice/lip-sync | timing, mouth-motion, dialogue beat, audio/visual sync lesson |
| Local production review | contact sheet, highlight still, video proof, print/display review, archive id |
| Adapter/provenance | LoRA/non-LoRA candidate, workflow adapter, negative example, trust-ledger record |



## Private Real-Reference Support Signals

Use `private_real_reference_support_signal` when approved private real-reference frames teach sequence grammar, pose progression, camera angle, closeness, engagement affect, body-contact continuity, positive-affect QC, or story progression QC. Do not collapse those frames into facial-expression-only support unless that is the actual operator directive.

The active generated source remains the scene/identity anchor unless Eddie explicitly promotes another anchor. Approved real references may guide QC/story/pose progression, but dataset, adapter, LoRA, evaluator, AvatarCore, or public/export use remains disabled until an explicit local admission gate promotes that downstream use.

## Local-First Avatar/Media Architecture Addendum

When media output connects to private avatar embodiment, adult/private reference practice, VRM/AvatarCore/PennyGPT targets, or future in-home control lanes, route the governance layer through `$local-first-private-avatar-media-governance` before any downstream promotion. This keeps local-first privacy, consent/likeness boundaries, operator-visible controls, and long-horizon physical/control safety gates separate from ordinary prompt/QC iteration.

Do not let this addendum mutate Comfy queues, Media workflows, model routes, standing config, recurring automations, public export, training, or device/control lanes. It only records candidate architecture and admission criteria.

## Required Learning Record

Use this compact record shape for handoff packets or local workstream receipts:

```json
{
  "skill": "media-learning-feedback-loop",
  "record_id": "stable local id",
  "source_output_id": "sanitized id or local catalog id",
  "output_type": "image|video|contact_sheet|clip|audio_visual_pair|print_review|other",
  "learning_signal": "keeper_positive_candidate|reject_negative_example|qc_gap|operator_acceptance_signal|workflow_route_signal|downstream_target_signal|private_real_reference_support_signal",
  "source_reference_class": "approved_real_ref|generated_anchor|generated_keeper|support_ref|reject_example|dataset_adapter_candidate|other",
  "support_dimensions": [],
  "operator_signal": "keeper|reject|ranked|needs_retry|support_only|unknown",
  "dimensions": ["identity", "anatomy", "continuity"],
  "positive_lessons": [],
  "negative_lessons": [],
  "prompt_or_workflow_repair": [],
  "downstream_candidate_targets": [],
  "downstream_use_allowed": false,
  "training_admission_state": "not_training_source|candidate|admitted|blocked_negative_example",
  "acceptance_boundary": "operator_visible_acceptance_required",
  "privacy_class": "private_local",
  "local_only": true,
  "evidence_paths": [],
  "next_owner_skill": "media-output-anchor-qc|starframe-adapter-provenance-registry|dataset-provenance-manifest-governance|other"
}
```

## Admission Gates

Before a media learning record can become a skill update, adapter, dataset source, LoRA candidate, MetaHuman reference, or standing dashboard card, require:

1. visible operator evidence or explicit support-only classification,
2. keeper/reject separation,
3. source/hash/catalog provenance when available,
4. privacy/security scan of any exportable text,
5. owning-lane validation for AvatarCore, voice/lip-sync, PC Control, MetaHarness, Media Workbench, or training workbench,
6. Skill Arbiter validation for any changed skill: quick validation, skill audit, request-neutering audit, local-compute blocker audit, artifact hygiene, and repo-local tests when available.

## Guardrails

- Do not clear queues, submit jobs, edit Comfy workflows, start training, start GPUs, or mutate media runtimes from this skill.
- Do not treat a local LLM, generated text summary, hash, or backend receipt as acceptance.
- Do not turn rejects into positive examples; use them for avoidance, repair, or evaluator criteria only.
- Do not export private media paths, images, adult/private context, or internal rationale to public surfaces.
- Do not replace Eddie's requested target with a weaker substitute. Classify the failure and route to the capable local workflow.
- Do not promote downstream target references until the target lane confirms its own visible proof.

## Required Handoff

Return:

- `summary`: what media taught and which domains it improves.
- `verification`: evidence ids, hashes when available, and validation gates run.
- `handoff`: next owner skill/lane and whether the record is support-only, candidate, admitted, rejected, or quarantined.
- `trust_ledger`: non-actions, privacy class, keeper/reject boundary, and downstream/training admission state.

## Companion Skills

- `$media-output-anchor-qc`
- `$starframe-adapter-provenance-registry`
- `$dataset-provenance-manifest-governance`
- `$catalog-snapshot-consistency`
- `$avatarcore-metahuman-clothing-workflow`
- `$distributed-voice-plane-governance`
- `$local-compute-usage`
- `$local-first-private-avatar-media-governance`
