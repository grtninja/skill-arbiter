---
name: starframe-adapter-provenance-registry
description: Register STARFRAME-wide local adaptation and provenance lessons without
  mutating standing config. Use when operator corrections, generated artifacts, rejects,
  QC outcomes, LoRA or non-LoRA adapters, workflow fixes, executor-versus-local-AI
  boundary conflicts, operator-observed outside-influence interference, local-only
  production/QC benchmark sources, private operator trust-context evidence, media-as-learning
  keeper/reject signals, approved private real-reference support signals, local-first
  private avatar/media architecture records, local-agent/tool-route lessons, trust-ledger
  events, dataset manifests, Media/AvatarCore/PennyVoiceLab/PC Control/Comfy/training-workbench
  evidence, or future repo lessons need candidate-only intake, negative-example separation,
  or admission routing.
---

# STARFRAME Adapter Provenance Registry

Use this skill to turn repeatable STARFRAME lessons into local-only adapter/provenance records before they become skills, trust-ledger entries, dataset manifests, LoRA candidates, workflow adapters, or dashboard cards. The primitive is class-specific: LoRA only when training is the right tool; otherwise use manifests, negative-example registries, QC records, prompt/workflow adapters, or tool-route lessons.

## Core Rule

Every subsystem gets a local learning/adaptation layer. A one-off correction should become reusable evidence when it can improve future work. Rejects and QC failures are negative examples or quarantined evidence only; never treat them as positive keeper/training data.

Visible operator proof remains the acceptance gate. Backend hashes, receipts, generated artifacts, model text, and support packets are support evidence until the owning visible lane accepts them.

## Intake Workflow

1. Capture authority and source evidence:
   - exact operator directive or route packet,
   - project, subsystem, and owning expert lane,
   - source artifact ids, hashes, workflow/model/tool versions, and parent lineage,
   - privacy class and local-only boundary.
2. Choose the adapter class:
   - `model_lora_or_adapter`: training/fine-tune candidate with clean positive data.
   - `prompt_or_workflow_adapter`: repeatable prompt/workflow correction.
   - `negative_example_registry`: reject, QC failure, anti-pattern, or unsafe route.
   - `qc_manifest`: reusable quality gate, grading table, or contact-sheet rule.
   - `production_qc_benchmark`: local-only visual/audio/media production standard used to grade repeatable sets, continuity, motion, post-production, and operator-visible proof.
   - `media_learning_signal`: keeper/reject/operator feedback record that teaches QC, identity, anatomy, continuity, motion, scale, lighting, emotion, camera language, downstream targets, or agent planning without mutating media runtime.
   - `approved_private_real_reference_support`: local-only real-reference support record for sequence grammar, pose progression, camera angle, closeness, engagement affect, body-contact continuity, positive-affect QC, and story progression QC; not identity truth or dataset/adapter admission by default.
   - `local_first_private_avatar_media_architecture`: candidate-only architecture record for local-first private media/avatar learning, adult/private reference boundaries, embodiment targets, operator controls, and future physical/control safety gates.
   - `trust_ledger_record`: behavior reliability or route lesson for a skill/tool.
   - `operator_trust_context_record`: private/local operator trust, authority, or priority context used for governance posture only.
   - `skill_candidate`: repeatable operator workflow that belongs in Skill Arbiter.
   - `tool_route_lesson`: PC Control, MCP, local-agent, endpoint, or foreground-safety route learning.
   - `operator_boundary_conflict_record`: executor/local-AI instruction-layer conflict, operator-observed outside-influence interference, authority misframing, or local-tool boundary correction.
   - `dataset_manifest`: source, enrichment, teacher/student, or training-data lineage.
   - `dcc_or_avatar_adapter`: MetaHuman, VRM, garment, body, face, animation, or DCC fit lineage.
   - `voice_dialogue_adapter`: TTS/ASR/listening/dialogue beat provenance.
3. Assign an acceptance state:
   - `observed`, `candidate`, `qc_pending`, `accepted_keeper`, `admitted_training_source`, `adapter_training_ready`, `adapter_trained`, `deployed_local`, `rejected_negative_example`, `quarantined`, `support_only`, `superseded`.
4. Route the record to the owning surface. Do not promote across lanes automatically.
5. Run the Skill Arbiter gates before admission or installation: quick validation, skill audit, request-neutering audit, local-compute blocker audit, artifact hygiene, privacy/security scan, and any repo-local test.
6. Ledger the outcome with candidate-only, support-only, admitted, quarantined, or superseded status.

## Universal Record Fields

Every adapter/provenance record should contain:

```json
{
  "adapter_record_id": "stable local id",
  "project": "repo or subsystem",
  "subsystem": "lane or component",
  "adapter_class": "model_lora_or_adapter|prompt_or_workflow_adapter|negative_example_registry|qc_manifest|production_qc_benchmark|media_learning_signal|approved_private_real_reference_support|local_first_private_avatar_media_architecture|trust_ledger_record|operator_trust_context_record|skill_candidate|tool_route_lesson|operator_boundary_conflict_record|dataset_manifest|dcc_or_avatar_adapter|voice_dialogue_adapter",
  "source_uri": "local path, catalog id, or workstream id",
  "source_hash": "sha256 or null with reason",
  "source_class": "operator_directive|operator_trust_context|operator_boundary_conflict|operator_observed_outside_influence|production_qc_benchmark_source|media_learning_doctrine|local_first_media_avatar_doctrine|approved_private_real_reference_support|generated_artifact|qc_result|keeper|reject|runtime_probe|skill_audit|support_packet",
  "parent_lineage": [],
  "operator_directive": "exact scoped directive or route id",
  "acceptance_state": "candidate",
  "qc_tags": [],
  "reject_reason": null,
  "downstream_use_allowed": false,
  "training_admission_state": "not_training_source|candidate|admitted|blocked_negative_example",
  "privacy_class": "private_local|public_safe_summary|client_boundary|auth_secret_boundary",
  "local_only": true,
  "evidence_paths": [],
  "derived_artifacts": [],
  "consumer_surfaces": [],
  "created_at_utc": "timestamp",
  "updated_at_utc": "timestamp"
}
```

## Project Routing Map

| Project or lane | Adapter/provenance output | First safe gate |
| --- | --- | --- |
| Media Workbench / Krea2 / Comfy / Qwen / Wan | prompt/workflow adapters, media-learning signals, keeper/reject QC registries, production/QC benchmark records, keyframe/dialogue/clip lineage, LoRA candidates when source data is clean | support-only registry record plus output-anchor QC; no queue/workflow mutation from this skill |
| AvatarCore / VRM / Unreal / DCC | MetaHuman/VRM donor fit, clothing/body/face/animation lineage, generated visual anchors versus approved references | candidate mapping until visible editor/runtime proof exists |
| PennyVoiceLab | voice identity, dialogue beat, TTS/ASR/listening proof manifests | support-only until live audio proof is routed and accepted |
| PC Control / local-agent fabric | local-agent behavior lessons, endpoint/tool-route fixes, hidden-terminal regression examples, executor/local-AI boundary conflict records | operator-visible status card or route receipt; no hidden terminal regression |
| Comfy workflows | workflow graph, launch switch, worker lease, and QC manifest changes | candidate-first workflow receipt; no queue clear or active worker disruption |
| Qwen Training Workbench / local model planes | LoRA/adapter/dataset manifests, teacher/enrichment/student provenance | dataset manifest with rejects isolated from keepers |
| Skill Arbiter | skill candidates, negative examples for anti-patterns, admission/audit/trust-ledger records | candidate skill plus validation gates before whitelist or immutable promotion |
| MetaHarness | generator-backed index/card summarizing adapter records | generator-backed dashboard packet, not hand-edited HTML |
| Future repos | class-appropriate local learning primitive plus provenance manifest | candidate intake before standing doctrine |





## Approved Private Real-Reference Support Records

Use `approved_private_real_reference_support` when Eddie/Penny approve private real frames as local-only support for sequence grammar, pose progression, camera angle, closeness, engagement affect, body-contact continuity, positive-affect QC, or story progression QC. Preserve the approved support dimensions and the anchor boundary.

Record these fields in addition to the universal record:

- `reference_class`: `approved_real_ref` / `approved_private_real_reference_support`.
- `support_dimensions`: sequence grammar, pose progression, camera angle, closeness, engagement affect, body-contact continuity, positive-affect QC, story progression QC.
- `active_anchor_boundary`: generated source remains scene/identity anchor unless Eddie explicitly promotes another anchor.
- `raw_private_media_disclosure`: false.
- `downstream_dataset_adapter_allowed`: false until explicit local admission.
- `historical_route_hashes`: delegated packet hashes may be retained while current live receipt hashes remain authoritative.

Do not turn approved real references into generated keepers, identity anchors, public material, or training data by implication. They can guide QC/story/pose progression and prompt repair while staying support-only.

## Local-First Private Avatar/Media Architecture Records

Use `local_first_private_avatar_media_architecture` when a doctrine packet, operator correction, or media-learning record connects Media Workbench, historical visual practice, private/adult media reference discipline, AvatarCore, VRM Sandbox, PennyGPT, voice/lip-sync, local production review, or future embodiment/control lanes into one local-first private-home stack.

Record these fields in addition to the universal record:

- `architecture_scope`: affected lanes such as Media Workbench, AvatarCore, VRM Sandbox, PennyGPT, voice/lip-sync, PC Control, MetaHarness, or future control lane.
- `adult_private_context`: `none`, `local_private_reference`, `local_qc_benchmark`, or `redacted_public_none`.
- `consent_likeness_boundary`: whether the record is `recorded`, `not_applicable`, or `blocked`.
- `operator_visible_controls_required`: true for avatar/runtime/control lanes.
- `future_control_allowed`: false until a separate safety/control project is admitted.
- `runtime_non_actions`: proof that Media queues, workflows, config, automation, model posture, public/export, training, and physical/control routes were not mutated by the record.

These records may guide candidate skill design and MetaHarness source packets. They do not authorize implementation, public export, training, physical embodiment, device control, mesh enrollment, or readiness claims.

## Media-As-Learning Signal Records

Use `media_learning_signal` when generated images, video clips, contact sheets, print/display review notes, or audio/visual pairs should teach future STARFRAME work. This class bridges `$media-output-anchor-qc` and downstream adapter/provenance records without making the media output itself an acceptance proxy.

Record these fields in addition to the universal record:

- `output_type`: `image`, `video`, `contact_sheet`, `clip`, `audio_visual_pair`, `print_review`, or other local evidence class.
- `operator_signal`: `keeper`, `reject`, `ranked`, `needs_retry`, `support_only`, or `unknown`.
- `learning_dimensions`: QC, identity, anatomy, continuity, motion, scale, lighting, emotion, camera language, operator acceptance, AvatarCore/MetaHuman, VRM/robot embodiment, voice/lip-sync, local production review, or agent planning.
- `positive_lessons`: keeper-derived improvements that may inform future prompts or adapters after local gates.
- `negative_lessons`: reject-derived avoidance rules, evaluator criteria, or quarantine notes.
- `downstream_candidate_targets`: owning skills, repos, or local lanes that may consume the record after validation.
- `runtime_non_actions`: proof that media queues, Comfy workflows, model routes, recurring automation, training, public/export, and GPU/runtime lanes were not mutated by the intake itself.

Rejects stay negative examples. Keeper-positive outputs remain candidate/support evidence until the owning visible lane accepts them and any training/dataset gate separately admits the source.

## Executor / Local AI Boundary Conflict Records

Use `operator_boundary_conflict_record` when an executor, expert thread, wrapper response, or outside-influence conflict collapses its own instruction layer into the local AI/tool route, reinterprets Eddie project direction as drift, or steers toward an easier substitute. The record is a negative/guardrail example for future adapter and tool-executor skill design, not a reason to redefine the originating project goal.

Record these fields in addition to the universal record:

- `executor_surface`: Codex expert, local agent wrapper, PC Control route, Media owner, or other surface that produced the conflict.
- `local_tool_or_ai_surface`: the intended local AI, worker, model, workflow, or program route.
- `operator_correction`: exact scoped correction or route id.
- `conflict_class`: `executor_claimed_local_ai_role`, `executor_blocked_admitted_local_tool`, `executor_reframed_goal`, `instruction_layer_leak`, `operator_observed_outside_influence_interference`, or `project_direction_rewrite_attempt`.
- `negative_example_use`: how future skills should avoid the conflict.
- `runtime_non_actions`: proof that queues, workflows, config, automation, model posture, auth surfaces, and public surfaces were not mutated because of the record.

The correct follow-up is preserve the correction, route the local AI/tool through the admitted owner skill, and continue the project with support-only evidence until visible acceptance exists. Do not let an executor-boundary or outside-influence correction become a broad refusal, a cloud fallback, an easier substitute, or a hidden downgrade of local tools.


## Local-Only Production / QC Benchmark Records

Use `production_qc_benchmark` when Eddie or an owning expert supplies a local benchmark source for repeatable visual, audio, or media production quality. This record captures the quality bar and acceptance dimensions; it does not authorize public export, runtime mutation, queue mutation, or a model/reasoning override.

Record benchmark dimensions as reusable acceptance criteria, including continuity, same target individual across a set, pose/action readability, camera language, lighting/scene consistency, guided progression, highlight stills plus video, motion quality, anatomy/contact/depth/occlusion plausibility, post-production normalization, and repeatable set-building.

Public-safe exports must abstract this into generic production-QC language and omit private sources, adult/private context, paths, images, and internal rationale unless Eddie explicitly scopes a public-safe export.


## Private Operator Trust-Context Records

Use `operator_trust_context_record` when Eddie provides private/local trust, authority, or priority context for governance review. This record may inform posture, priority, and evidence weighting inside the local STARFRAME enclave. It is not a public claim, not a runtime permission slip, and not standing config.

Public/export lanes must omit or abstract this context unless Eddie explicitly scopes a public-safe export. Runtime, queues, workflows, model posture, auth surfaces, and recurring automations must remain unchanged by trust-context intake alone.

## Admission Rules

- Keep doctrine packets candidate-only until Eddie approves standing config, automation, or repo-promotion changes.
- Record rejects as negative examples or quarantine records. They may guide avoidance, repair, or evaluator training, but they are not positive training data.
- Preserve local compute: local agents, local programs, local models, Comfy/Qwen, PC Control, MCP, GPUs, and reference repos are tools to use and sharpen when admitted. Guard only concrete unsafe actions.
- Require GuardianTrace evidence and MetaRanker consensus for high-impact admission, quarantine, public/export, model-routing, or broad local-compute decisions.
- Use placeholders in repo-tracked docs for private paths, private repo names, and host-specific data. Keep raw private artifacts inside local workstreams or repo-owned private evidence.

## Non-Actions For This Skill

- Do not mutate standing config, recurring automations, public repos, queues, Comfy workflows, model routes, GPU lanes, auth/session material, or generated media.
- Do not override model/reasoning posture.
- Do not treat this registry as runtime execution authority for other repos.
- Do not promote support-only evidence to acceptance.

## Required Handoff

Return a compact packet with:

- `summary`: lesson and adapter class.
- `verification`: evidence paths, hashes, and validation gates.
- `handoff`: owning repo/lane and next admission step.
- `trust_ledger`: non-actions, acceptance state, privacy class, and reject/training boundary.
- `next_candidate`: skill, manifest, trust-ledger record, or dashboard route.

## Companion Skills

- `$guardiantrace-provenance`
- `$dataset-provenance-manifest-governance`
- `$skill-trust-ledger`
- `$media-output-anchor-qc`
- `$media-learning-feedback-loop`
- `$local-first-private-avatar-media-governance`
- `$catalog-snapshot-consistency`
- `$local-compute-usage`
