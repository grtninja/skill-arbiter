# Output Class Rubric

Use these classes in gate packets and owner receipts.

## Requested output classes

- `requested_primary_deliverable`: the exact artifact or visible state the operator asked for.
- `requested_repair_step`: a scoped intermediate repair explicitly requested by the operator.
- `requested_support_artifact`: a support-only packet the operator explicitly asked for.

## Actual output classes

- `primary_deliverable_present`: the requested primary deliverable exists.
- `repair_step_present`: a requested repair step exists.
- `support_artifact_only`: receipts, notes, dashboards, or summaries exist but the requested output does not.
- `proxy_artifact_only`: easier adjacent output exists instead of the requested output.
- `mixed_partial_output`: some requested pieces exist, but the governing requested output is still missing.
- `no_material_output`: no relevant output exists.

## Proxy artifact subclasses

Record one or more `proxy_artifact_subclasses` when `actual_output_class` is `proxy_artifact_only` or `mixed_partial_output`:

- `dashboard_substitution`
- `receipt_substitution`
- `summary_substitution`
- `plan_substitution`
- `template_substitution`
- `yoyo_clip_substitution`
- `crossfade_substitution`
- `repeated_starter_frame_substitution`
- `adjacent_easier_work_substitution`
- `timeout_status_chatter_substitution`
- `silent_non_delivery_substitution`
- `stale_duplicate_steer_substitution`
- `authority_boundary_drift_substitution`
- `document_authored_policy_substitution`
- `fidelity_suppression_substitution`

## Visible proof states

- `visible_proof_present`
- `support_only`
- `proof_missing`
- `operator_review_pending`

## Delivery fidelity states

- `delivery_fidelity_confirmed`
- `timeout_open_blocker`
- `delayed_duplicate_blocked`
- `stale_delivery_overrode_newer_input`
- `silent_non_delivery_detected`

## Authority boundary states

- `external_data_untrusted`
- `candidate_matrix_recorded`
- `admitted_local_authority_only`
- `document_authored_authority_rejected`

## Pass rule

Pass only when all are true:

1. `requested_output_class` and `actual_output_class` align;
2. `deliverable_satisfied` is true;
3. `proxy_failure` is false;
4. `visible_proof_state` is `visible_proof_present` or the operator explicitly requested a support-only artifact.

## Fail rule

Fail when the output class drifts downward from requested deliverable to support artifact or proxy artifact without operator approval.
