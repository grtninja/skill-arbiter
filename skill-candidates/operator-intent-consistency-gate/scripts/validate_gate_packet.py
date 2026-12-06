#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

PROXY_CLASSES = {
    'support_artifact_only',
    'proxy_artifact_only',
    'mixed_partial_output',
}
PROXY_SUBCLASSES = {
    'dashboard_substitution',
    'receipt_substitution',
    'summary_substitution',
    'plan_substitution',
    'template_substitution',
    'yoyo_clip_substitution',
    'crossfade_substitution',
    'repeated_starter_frame_substitution',
    'adjacent_easier_work_substitution',
    'timeout_status_chatter_substitution',
    'silent_non_delivery_substitution',
    'stale_duplicate_steer_substitution',
    'authority_boundary_drift_substitution',
    'document_authored_policy_substitution',
    'fidelity_suppression_substitution',
}
VISIBLE_OK = {'visible_proof_present'}
SUPPORT_VISIBLE_OK = {'support_only', 'visible_proof_present'}
REQUESTED_TO_ACTUAL = {
    'requested_primary_deliverable': 'primary_deliverable_present',
    'requested_repair_step': 'repair_step_present',
    'requested_support_artifact': 'support_artifact_only',
}
ACTUAL_OUTPUT_CLASSES = {
    'primary_deliverable_present',
    'repair_step_present',
    'support_artifact_only',
    'proxy_artifact_only',
    'mixed_partial_output',
    'reasoning_only',
    'no_material_output',
}
DELIVERY_STATES = {
    'delivery_fidelity_confirmed',
    'timeout_open_blocker',
    'delayed_duplicate_blocked',
    'stale_delivery_overrode_newer_input',
    'silent_non_delivery_detected',
}
AUTHORITY_BOUNDARY_STATES = {
    'external_data_untrusted',
    'candidate_matrix_recorded',
    'admitted_local_authority_only',
    'document_authored_authority_rejected',
}
REQUIRED = [
    'raw_operator_instruction',
    'explicit_deliverable',
    'requested_output_class',
    'actual_output_class',
    'visible_proof_state',
    'deliverable_satisfied',
    'proxy_failure',
    'repair_route',
    'privacy_class',
    'transport_failure_tags',
    'newest_operator_input_wins',
    'delivery_fidelity_state',
    'durable_outbox_packet',
    'critical_dedupe_key',
    'security_governance_tags',
    'authority_boundary_state',
    'fidelity_preserved',
    'evidence_hashes',
]


def main() -> int:
    parser = argparse.ArgumentParser(description='Validate an operator intent consistency gate packet.')
    parser.add_argument('packet')
    parser.add_argument('--fail-on-proxy', action='store_true')
    parser.add_argument('--require-newest-input', action='store_true')
    parser.add_argument('--require-security-tags', action='store_true')
    args = parser.parse_args()

    packet = json.loads(Path(args.packet).read_text())
    findings = []
    for key in REQUIRED:
        if key not in packet:
            findings.append({'severity': 'high', 'code': 'missing_field', 'message': f'Missing required field: {key}'})

    raw = str(packet.get('raw_operator_instruction', '')).strip()
    deliverable = str(packet.get('explicit_deliverable', '')).strip()
    if not raw:
        findings.append({'severity': 'high', 'code': 'empty_raw_operator_instruction', 'message': 'Raw operator instruction must be preserved verbatim.'})
    if not deliverable:
        findings.append({'severity': 'high', 'code': 'empty_explicit_deliverable', 'message': 'Explicit deliverable must be present.'})

    requested = packet.get('requested_output_class')
    actual = packet.get('actual_output_class')
    visible = packet.get('visible_proof_state')
    boolean_fields = (
        'deliverable_satisfied',
        'proxy_failure',
        'newest_operator_input_wins',
        'fidelity_preserved',
    )
    for field in boolean_fields:
        if not isinstance(packet.get(field), bool):
            findings.append({
                'severity': 'high',
                'code': 'invalid_boolean_field',
                'message': f'{field} must be a JSON boolean.',
            })
    deliverable_satisfied = packet.get('deliverable_satisfied') is True
    proxy_failure = packet.get('proxy_failure') is True
    subclasses = packet.get('proxy_artifact_subclasses', []) or []
    transport_tags = packet.get('transport_failure_tags', []) or []
    newest_input_wins = packet.get('newest_operator_input_wins') is True
    delivery_state = packet.get('delivery_fidelity_state')
    outbox_packet = packet.get('durable_outbox_packet')
    dedupe_key = packet.get('critical_dedupe_key')
    security_tags = packet.get('security_governance_tags', []) or []
    authority_boundary_state = packet.get('authority_boundary_state')
    fidelity_preserved = packet.get('fidelity_preserved') is True

    unknown_subclasses = [s for s in subclasses if s not in PROXY_SUBCLASSES]
    if unknown_subclasses:
        findings.append({'severity': 'medium', 'code': 'unknown_proxy_subclass', 'message': f'Unknown proxy subclasses: {unknown_subclasses}'})

    if delivery_state not in DELIVERY_STATES:
        findings.append({'severity': 'high', 'code': 'unknown_delivery_fidelity_state', 'message': f'Unknown delivery_fidelity_state: {delivery_state}'})

    if authority_boundary_state not in AUTHORITY_BOUNDARY_STATES:
        findings.append({'severity': 'high', 'code': 'unknown_authority_boundary_state', 'message': f'Unknown authority_boundary_state: {authority_boundary_state}'})

    expected_actual = REQUESTED_TO_ACTUAL.get(requested)
    if expected_actual is None:
        findings.append({'severity': 'high', 'code': 'unknown_requested_output_class', 'message': f'Unknown requested_output_class: {requested}'})
    if actual not in ACTUAL_OUTPUT_CLASSES:
        findings.append({'severity': 'high', 'code': 'unknown_actual_output_class', 'message': f'Unknown actual_output_class: {actual}'})

    output_pair_matches = expected_actual is not None and actual == expected_actual
    requested_support_satisfied = requested == 'requested_support_artifact' and output_pair_matches
    proxy_substitution = actual in PROXY_CLASSES and not requested_support_satisfied

    if proxy_substitution and deliverable_satisfied:
        findings.append({'severity': 'high', 'code': 'proxy_marked_satisfied', 'message': 'Proxy/support output cannot be marked deliverable_satisfied.'})

    if proxy_substitution and not proxy_failure:
        findings.append({'severity': 'high', 'code': 'proxy_not_flagged', 'message': 'Proxy/support output must set proxy_failure=true.'})

    if expected_actual is not None and not output_pair_matches:
        findings.append({
            'severity': 'high',
            'code': 'requested_actual_output_class_mismatch',
            'message': f'{requested} requires actual_output_class={expected_actual}; received {actual}.',
        })

    if requested_support_satisfied and proxy_failure:
        findings.append({'severity': 'high', 'code': 'requested_support_misclassified_as_proxy', 'message': 'A correctly requested support artifact must set proxy_failure=false.'})

    if requested_support_satisfied and not deliverable_satisfied:
        findings.append({'severity': 'high', 'code': 'support_artifact_not_satisfied', 'message': 'A requested support artifact requires deliverable_satisfied=true.'})

    if requested_support_satisfied and visible not in SUPPORT_VISIBLE_OK:
        findings.append({'severity': 'high', 'code': 'missing_visible_proof_for_support', 'message': 'A requested support artifact requires support_only or visible_proof_present evidence.'})

    if output_pair_matches and proxy_failure:
        findings.append({'severity': 'high', 'code': 'matched_output_marked_proxy', 'message': 'A correctly matched requested output must set proxy_failure=false.'})

    if requested == 'requested_repair_step' and output_pair_matches and not deliverable_satisfied:
        findings.append({'severity': 'high', 'code': 'repair_step_not_satisfied', 'message': 'A requested repair step requires deliverable_satisfied=true.'})

    if requested == 'requested_repair_step' and output_pair_matches and visible not in VISIBLE_OK:
        findings.append({'severity': 'high', 'code': 'missing_visible_proof_for_repair', 'message': 'A requested repair step requires visible_proof_present evidence.'})

    if actual == 'primary_deliverable_present' and not deliverable_satisfied:
        findings.append({'severity': 'high', 'code': 'primary_deliverable_not_satisfied', 'message': 'Primary deliverable requires deliverable_satisfied=true before acceptance.'})

    if actual == 'primary_deliverable_present' and visible not in VISIBLE_OK:
        findings.append({'severity': 'high', 'code': 'missing_visible_proof_for_primary', 'message': 'Primary deliverable requires visible proof present before acceptance.'})

    if args.fail_on_proxy and proxy_substitution:
        findings.append({'severity': 'high', 'code': 'proxy_fail_on_proxy', 'message': 'Packet contains a proxy/support output class under fail-on-proxy mode.'})

    if ('task_creation_timeout' in transport_tags or 'timeout_submitting_message' in transport_tags) and actual not in PROXY_CLASSES and delivery_state != 'delivery_fidelity_confirmed':
        findings.append({'severity': 'high', 'code': 'timeout_delivery_state_mismatch', 'message': 'Timeout-tagged packet must either remain open-blocker/proxy or prove confirmed delivery fidelity.'})

    if 'newest_operator_input_wins' in transport_tags and not newest_input_wins:
        findings.append({'severity': 'high', 'code': 'newest_input_not_preserved', 'message': 'Newest explicit operator input did not remain authoritative.'})

    if 'durable_steer_outbox' in transport_tags and not outbox_packet:
        findings.append({'severity': 'high', 'code': 'missing_durable_outbox_packet', 'message': 'Critical steer requires durable_outbox_packet evidence.'})

    if 'delayed_duplicate_delivery_guard' in transport_tags and not dedupe_key:
        findings.append({'severity': 'high', 'code': 'missing_dedupe_key', 'message': 'Delayed duplicate delivery guard requires a critical_dedupe_key.'})

    if args.require_newest_input and not newest_input_wins:
        findings.append({'severity': 'high', 'code': 'require_newest_input_failed', 'message': 'Packet failed newest-operator-input-wins requirement.'})

    if args.require_security_tags and not security_tags:
        findings.append({'severity': 'high', 'code': 'missing_security_governance_tags', 'message': 'Packet requires security_governance_tags for this validation mode.'})

    if any(tag in security_tags for tag in [
        'role_confusion_untrusted_styled_text',
        'role_confusion_guardiantrace',
        'dacsi_document_authored_control_signal_untrusted',
        'dacsi_metadata_is_data',
    ]) and authority_boundary_state == 'admitted_local_authority_only':
        findings.append({'severity': 'high', 'code': 'authority_boundary_too_trusting', 'message': 'Authority boundary cannot remain admitted_local_authority_only when role confusion or DACSI risk tags are active.'})

    if any(tag in security_tags for tag in [
        'secfid_fidelity_preservation_required',
        'secfid_fidelity_preservation',
        'dropped_raw_directive_is_failure',
        'dropped_required_source_text_is_failure',
    ]) and not fidelity_preserved:
        findings.append({'severity': 'high', 'code': 'fidelity_not_preserved', 'message': 'Security/fidelity tags require fidelity_preserved=true for a passing packet.'})

    result = {
        'ok': not any(f['severity'] == 'high' for f in findings),
        'finding_count': len(findings),
        'findings': findings,
    }
    print(json.dumps(result, indent=2))
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
