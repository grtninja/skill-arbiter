---
name: media-output-anchor-qc
description: Grade local media-generation outputs against Eddie/operator-ranked anchors,
  media-as-learning feedback dimensions, private production/QC benchmark dimensions,
  prompt intent, visible body/pose evidence, source-lock requirements, and support-versus-acceptance
  boundaries. Use for Krea2, Comfy, Qwen, Penny, AvatarCore, contact sheets, crop/occlusion
  defects, prompt repair, keeper ranking, or when generated media may become a reference
  for downstream MetaHuman/VRM work.
---

# Media Output Anchor QC

Use this skill after a media output exists and before it is called a keeper, prompt success, AvatarCore target, MetaHuman reference, or training/reference candidate. The skill converts recent operator/chat evidence into repeatable quality gates: anchors teach the next prompt, but Eddie-visible acceptance remains the finish gate.

## Inputs

Collect only local/private evidence:

- output image/video path or sanitized catalog id
- output hash when available
- prompt body and workflow id
- worker/lane id
- current S/S+/S- anchor list or contact sheet
- operator notes or chat steer that changed the target
- downstream target, such as prompt retry, contact sheet, AvatarCore reference, or MetaHuman target packet

## QC Classification

Assign one classification per output:

- `S_plus_anchor`: exceptional identity, composition, anatomy, emotion, and downstream usefulness.
- `S_anchor`: strong keeper/reference candidate with minor defects recorded.
- `S_minus_anchor`: useful style/pose reference but needs prompt or workflow repair.
- `support_positive`: useful evidence for a route, not acceptance.
- `retry_prompt_patch`: defect is clear enough to write a next prompt patch.
- `route_wrong`: workflow or conditioning path failed the request.
- `rejected_not_for_promotion`: keep evidence for learning, block promotion.

## Quality Gates

Review these gates explicitly:

1. Prompt fidelity: requested scene, wardrobe, pose, and private art direction are preserved.
2. Identity/face: Penny/person identity remains consistent with the active source lock.
3. Body/anatomy: proportions, limb count, hand detail, and body continuity are believable.
4. Frame/crop: the requested full frame, head-to-toe, head-to-thighs, or close POV is actually visible.
5. Hands/tattoo/invariants: required hands, tattoo, jewelry, outfit, or body marks are visible when the prompt asks for them.
6. Occlusion: bubbles, sheets, props, hair, water, or clothing support the composition instead of hiding the requested proof.
7. Lighting/camera: camera distance, angle, focus, and realism match the target anchor class.
8. Artifacts: text, watermark, duplicated features, melted fingers, warped objects, or plastic smoothing are recorded as repair notes.
9. Downstream boundary: image quality alone does not prove MetaHuman, VRM, garment, or app readiness.


## Private Production / QC Benchmark Dimensions

When a Media Workbench or future visual-project output is meant to approach production quality, grade the complete set rather than one cherry-picked still. Treat this as local-only benchmark evidence, not public export material.

Add these dimensions to the QC receipt when relevant:

1. Continuity across stills, video clips, and final assembly.
2. Same target individual across the complete set.
3. Pose grammar and action readability.
4. Camera language, including first-person perspective when requested.
5. Lighting, environment, and scene consistency.
6. Guided progression with setup and follow-through.
7. Operator-visible highlight stills plus video sequence evidence.
8. Motion quality without distracting blur, shake, or temporal artifacts.
9. Body/anatomy, contact, depth, and occlusion plausibility.
10. Post-production normalization: upscale, FPS, audio, dialogue, and final QC where those lanes are in scope.
11. Repeatable set-building so future agents can reproduce the quality bar instead of relying on luck.
12. Project-priority integrity: a strong still, clip, or WAV cannot silently outrank an older active project that still has open operator-acceptance gates.

A single attractive output can be `support_positive` while still failing production continuity, motion, contact/depth, or post-production gates. Do not promote it beyond the evidence class it actually proves.



## Private Real-Reference QC Role

When a private real-reference set is approved as support, grade it by the approved support dimensions and keep it separate from generated anchors:

- `approved_real_ref`: real-reference support for sequence grammar, pose progression, camera angle, closeness, engagement affect, body-contact continuity, positive-affect QC, and story progression QC.
- `generated_anchor`: active generated scene/person/style anchor.
- `generated_keeper`: generated frame or clip ranked/accepted inside the current project.
- `reject_example`: negative example only.
- `dataset_adapter_candidate`: downstream training/adapter/evaluator candidate requiring explicit local admission.

A real-reference support set can improve prompts and QC without becoming identity truth, scene replacement, public material, or training data.

## Media-As-Learning Handoff

When an output teaches a repeatable lesson, append a learning handoff instead of leaving the lesson trapped in a single QC receipt. Use `$media-learning-feedback-loop` to preserve the cross-project record and `$starframe-adapter-provenance-registry` when the lesson becomes an adapter, negative-example registry, dataset manifest candidate, or skill-candidate entry.

Capture these fields when relevant:

```json
{
  "learning_signal": "keeper_positive_candidate|reject_negative_example|qc_gap|operator_acceptance_signal|workflow_route_signal|downstream_target_signal|private_real_reference_support_signal",
  "source_reference_class": "approved_real_ref|generated_anchor|generated_keeper|support_ref|reject_example|dataset_adapter_candidate|other",
  "learning_dimensions": ["identity", "anatomy", "continuity", "motion", "scale", "lighting", "emotion", "camera_language", "operator_acceptance"],
  "positive_lessons": [],
  "negative_lessons": [],
  "downstream_candidate_targets": ["AvatarCore", "PennyVoiceLab", "PC Control", "MetaHarness", "Training Workbench"],
  "downstream_use_allowed": false,
  "training_admission_state": "not_training_source|candidate|admitted|blocked_negative_example"
}
```

A keeper can support future prompts or references only after visible proof and downstream owner gates. A reject can improve prompts, evaluators, and guardrails, but it must remain negative-only unless Eddie explicitly reclassifies a derived artifact through a local admission gate.

If the reviewed output belongs to a future project while another project is still P0, the QC receipt must say that explicitly and preserve the current-project acceptance block. Good support evidence for Black Lingerie, for example, cannot silently bypass unresolved Bubble Bath final/voice gates.

## Prompt Repair Pattern

When a defect is specific, write a small prompt patch instead of a total rewrite:

```json
{
  "defect": "crop_or_occlusion_or_identity_or_hands",
  "keep": ["anchors and traits that worked"],
  "change": ["one to four concrete composition/workflow fixes"],
  "guard": "preserve request fidelity and visible proof",
  "next_route": "worker id or candidate-only handoff"
}
```

Use positive composition language first: `camera pulled back`, `entire seated figure visible`, `hands readable`, `tattoo readable`, `low side bubbles`, `clear body contour`, `source-lock face`. Negative prompt exclusions are support clauses, not the main instruction.

## Required Receipt

Write a QC receipt with:

```json
{
  "skill": "media-output-anchor-qc",
  "classification": "S_plus_anchor|S_anchor|S_minus_anchor|support_positive|retry_prompt_patch|route_wrong|rejected_not_for_promotion",
  "output_id": "sanitized id",
  "worker": "8003|8004|8005|other",
  "hash": "optional",
  "anchor_comparison": [],
  "passed_gates": [],
  "failed_gates": [],
  "prompt_patch": {},
  "acceptance_boundary": "operator_visible_acceptance_required"
}
```

## Guardrails

- Do not let a model, local LLM, hash, or backend route declare acceptance by text alone.
- Do not use support-positive Krea2/Comfy quality as proof that AvatarCore or MetaHuman is finished.
- Do not let a strong still, sequence plan, or audio candidate bypass an older project's active operator-acceptance gate.
- Do not rewrite Eddie's requested wardrobe, pose, or style into a weaker substitute; classify capability failure and route to a capable local workflow.
- Keep private media and reference paths local; use sanitized catalog ids when sharing across agents.

## Operator-Intent Anti-Proxy Gate

Run `$operator-intent-consistency-gate` whenever a lane is tempted to claim success from a pretty still, a support-positive QC receipt, a yoyo clip, or a backend artifact instead of the requested visible deliverable. In Stage6-style continuation work, a support-positive still is useful evidence but not completion of the requested moving sequence.

## Companion Skills

- `$media-krea2-worker-lease`
- `$media-audio-candidate-qc`
- `$media-source-locked-sequence-plan`
- `$media-learning-feedback-loop`
- `$starframe-adapter-provenance-registry`
- `$local-first-private-avatar-media-governance`
- `$penny-reference-locked-imagegen`
- `$catalog-snapshot-consistency`
- `$avatarcore-metahuman-clothing-workflow`
- `$local-compute-usage`
- `$operator-intent-consistency-gate`
