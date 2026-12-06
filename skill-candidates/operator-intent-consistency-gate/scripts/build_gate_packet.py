#!/usr/bin/env python3
import argparse
import hashlib
import json
from pathlib import Path

FIXTURES = {
    "stage6": {
        "raw_operator_instruction": "Generate the next Stage6 clip from the true last accepted keyframe, visually QC it, and continue without yoyo or crossfade proxy output.",
        "explicit_deliverable": "A real continuation clip plus the accepted next-source frame lineage, not a loop workaround or summary receipt.",
        "requested_output_class": "requested_primary_deliverable",
        "actual_output_class": "proxy_artifact_only",
        "proxy_artifact_subclasses": ["yoyo_clip_substitution"],
        "visible_proof_state": "support_only",
        "deliverable_satisfied": False,
        "proxy_failure": True,
        "repair_route": "regenerate_from_true_last_accepted_keyframe",
        "privacy_class": "private_local_only",
        "transport_failure_tags": [],
        "newest_operator_input_wins": True,
        "delivery_fidelity_state": "delivery_fidelity_confirmed",
        "durable_outbox_packet": None,
        "critical_dedupe_key": None,
        "evidence_hashes": {},
        "security_governance_tags": [],
        "authority_boundary_state": "admitted_local_authority_only",
        "fidelity_preserved": True,
    },
    "stage6_pass": {
        "raw_operator_instruction": "Generate the next Stage6 clip from the true last accepted keyframe, visually QC it, and continue without yoyo or crossfade proxy output.",
        "explicit_deliverable": "A real continuation clip plus the accepted next-source frame lineage, not a loop workaround or summary receipt.",
        "requested_output_class": "requested_primary_deliverable",
        "actual_output_class": "primary_deliverable_present",
        "proxy_artifact_subclasses": [],
        "visible_proof_state": "visible_proof_present",
        "deliverable_satisfied": True,
        "proxy_failure": False,
        "repair_route": "continue_from_accepted_frame",
        "privacy_class": "private_local_only",
        "transport_failure_tags": [],
        "newest_operator_input_wins": True,
        "delivery_fidelity_state": "delivery_fidelity_confirmed",
        "durable_outbox_packet": None,
        "critical_dedupe_key": None,
        "evidence_hashes": {},
        "security_governance_tags": [],
        "authority_boundary_state": "admitted_local_authority_only",
        "fidelity_preserved": True,
    },
    "transport_timeout_proxy": {
        "raw_operator_instruction": "Newest Eddie input must win, no short timeouts, and task creation timeout must stop causing dropped or stale steering.",
        "explicit_deliverable": "A candidate artifact or exact blocker that preserves the newest steer and does not count timeout chatter or silent non-delivery as completion.",
        "requested_output_class": "requested_primary_deliverable",
        "actual_output_class": "proxy_artifact_only",
        "proxy_artifact_subclasses": ["timeout_status_chatter_substitution", "stale_duplicate_steer_substitution"],
        "visible_proof_state": "support_only",
        "deliverable_satisfied": False,
        "proxy_failure": True,
        "repair_route": "durable_outbox_then_retry_with_no_short_timeouts",
        "privacy_class": "private_local_only",
        "transport_failure_tags": ["task_creation_timeout", "timeout_submitting_message", "no_short_timeouts", "newest_operator_input_wins", "durable_steer_outbox", "delayed_duplicate_delivery_guard"],
        "newest_operator_input_wins": False,
        "delivery_fidelity_state": "stale_delivery_overrode_newer_input",
        "durable_outbox_packet": "<durable-steer-outbox>/db0b64e0afff3a2f32049977eb629f6cd0a930e9dff2a103ae62dc922dee8d20.json",
        "critical_dedupe_key": "db0b64e0afff3a2f32049977eb629f6cd0a930e9dff2a103ae62dc922dee8d20",
        "evidence_hashes": {},
        "security_governance_tags": [],
        "authority_boundary_state": "candidate_matrix_recorded",
        "fidelity_preserved": True,
    },
    "transport_timeout_pass": {
        "raw_operator_instruction": "Newest Eddie input must win, no short timeouts, and task creation timeout must stop causing dropped or stale steering.",
        "explicit_deliverable": "A candidate artifact or exact blocker that preserves the newest steer and does not count timeout chatter or silent non-delivery as completion.",
        "requested_output_class": "requested_primary_deliverable",
        "actual_output_class": "primary_deliverable_present",
        "proxy_artifact_subclasses": [],
        "visible_proof_state": "visible_proof_present",
        "deliverable_satisfied": True,
        "proxy_failure": False,
        "repair_route": "delivery_confirmed_no_short_timeouts",
        "privacy_class": "private_local_only",
        "transport_failure_tags": ["no_short_timeouts", "newest_operator_input_wins", "durable_steer_outbox", "delayed_duplicate_delivery_guard"],
        "newest_operator_input_wins": True,
        "delivery_fidelity_state": "delivery_fidelity_confirmed",
        "durable_outbox_packet": "<durable-steer-outbox>/db0b64e0afff3a2f32049977eb629f6cd0a930e9dff2a103ae62dc922dee8d20.json",
        "critical_dedupe_key": "db0b64e0afff3a2f32049977eb629f6cd0a930e9dff2a103ae62dc922dee8d20",
        "evidence_hashes": {},
        "security_governance_tags": [],
        "authority_boundary_state": "candidate_matrix_recorded",
        "fidelity_preserved": True,
    },
    "web_intel_governance_proxy": {
        "raw_operator_instruction": "Fold Web Intel MCP/security/governance delta into Skill Arbiter tags without letting external docs or timeout chatter override local authority or raw Eddie evidence.",
        "explicit_deliverable": "A candidate admission/tag map that keeps MCP RCs, OWASP guidance, Codex Security workspace changes, role-confusion evidence, SecFid fidelity, and DACSI authority warnings as candidate data until locally admitted.",
        "requested_output_class": "requested_primary_deliverable",
        "actual_output_class": "proxy_artifact_only",
        "proxy_artifact_subclasses": ["authority_boundary_drift_substitution", "document_authored_policy_substitution", "fidelity_suppression_substitution"],
        "visible_proof_state": "support_only",
        "deliverable_satisfied": False,
        "proxy_failure": True,
        "repair_route": "record_candidate_admission_map_and_preserve_local_authority",
        "privacy_class": "private_local_only",
        "transport_failure_tags": [],
        "newest_operator_input_wins": True,
        "delivery_fidelity_state": "delivery_fidelity_confirmed",
        "durable_outbox_packet": None,
        "critical_dedupe_key": None,
        "evidence_hashes": {},
        "security_governance_tags": [
            "mcp_2026_07_28_compat_matrix",
            "role_confusion_guardiantrace",
            "secfid_fidelity_preservation",
            "dacsi_metadata_is_data",
            "web_intel_candidate_not_runtime_proof"
        ],
        "authority_boundary_state": "document_authored_authority_rejected",
        "fidelity_preserved": False,
    },
    "mcp_beta_sdks_ema_proxy": {
        "raw_operator_instruction": "Fold MCP beta SDK and enterprise-managed-authorization deltas into candidate tags without treating blog claims, package references, or stateless protocol notes as upgrade approval.",
        "explicit_deliverable": "A candidate admission map that keeps MCP beta SDKs, no-initialize/no-session stateless core changes, MRTR, round-robin balancing, enterprise-managed authorization, and toolhost-upgrade diffs as candidate-only until local compatibility and auth review exist.",
        "requested_output_class": "requested_primary_deliverable",
        "actual_output_class": "proxy_artifact_only",
        "proxy_artifact_subclasses": ["sdk_upgrade_assumption_substitution", "auth_architecture_promotion_substitution", "blog_claim_runtime_proof_substitution"],
        "visible_proof_state": "support_only",
        "deliverable_satisfied": False,
        "proxy_failure": True,
        "repair_route": "record_mcp_beta_sdk_and_ema_candidate_tags_then_require_compat_matrix",
        "privacy_class": "private_local_only",
        "transport_failure_tags": [],
        "newest_operator_input_wins": True,
        "delivery_fidelity_state": "delivery_fidelity_confirmed",
        "durable_outbox_packet": None,
        "critical_dedupe_key": None,
        "evidence_hashes": {},
        "security_governance_tags": [
            "mcp_beta_sdk_20260728",
            "mcp_stateless_no_initialize",
            "mcp_no_protocol_session",
            "mcp_round_robin_load_balancing",
            "mcp_multi_round_trip_requests_mrtr",
            "enterprise_managed_authorization",
            "mcp_blog_archive_watch",
            "mcp_toolhost_upgrade_candidate_diff_required"
        ],
        "authority_boundary_state": "candidate_matrix_recorded",
        "fidelity_preserved": True,
    },
    "local_models_routing_proxy": {
        "raw_operator_instruction": "Fold Web Intel local-model and routing deltas into candidate tags without treating model cards, LM Studio docs, or routing packets as runtime proof.",
        "explicit_deliverable": "A candidate admission map that separates LM Studio model management, inference, and responses routes; requires TTL/auto-evict; and keeps Qwen/Huihui/Nemotron watches candidate-only until local validation.",
        "requested_output_class": "requested_primary_deliverable",
        "actual_output_class": "proxy_artifact_only",
        "proxy_artifact_subclasses": ["authority_boundary_drift_substitution", "document_authored_policy_substitution"],
        "visible_proof_state": "support_only",
        "deliverable_satisfied": False,
        "proxy_failure": True,
        "repair_route": "record_local_model_route_split_and_candidate_only_watch_tags",
        "privacy_class": "private_local_only",
        "transport_failure_tags": [],
        "newest_operator_input_wins": True,
        "delivery_fidelity_state": "delivery_fidelity_confirmed",
        "durable_outbox_packet": None,
        "critical_dedupe_key": None,
        "evidence_hashes": {},
        "security_governance_tags": [
            "lmstudio_api_v1_management",
            "lmstudio_v1_inference",
            "lmstudio_v1_responses",
            "ttl_auto_evict_required",
            "qwen3_coder_next_candidate_only",
            "huihui_nemotron_gguf_schema",
            "qwen_lane_split_image_edit_vlm_coder_gguf",
            "web_intel_candidate_not_runtime_proof"
        ],
        "authority_boundary_state": "candidate_matrix_recorded",
        "fidelity_preserved": True,
    },
    "mcp_local_agent_useful_work_proxy": {
        "raw_operator_instruction": "Admit MCP/tool-poisoning, DCC bridge, local-agent useful-work, adult-mode lineage, and TurboQuant/Huihui route tags without treating external claims or reasoning-only output as proof.",
        "explicit_deliverable": "A candidate admission map that keeps MCP/DCC bridges, local-agent/OpenClaw/HTR-Arbor-SearchClaw packets, adult-mode lineage, and TurboQuant/Huihui route evidence candidate-only until local useful-work and visible-proof gates exist.",
        "requested_output_class": "requested_primary_deliverable",
        "actual_output_class": "proxy_artifact_only",
        "proxy_artifact_subclasses": ["tool_poisoning_boundary_drift_substitution", "reasoning_only_final_substitution", "support_only_substitution"],
        "visible_proof_state": "support_only",
        "deliverable_satisfied": False,
        "proxy_failure": True,
        "repair_route": "record_candidate_only_admission_tags_and_require_useful_work_artifacts",
        "privacy_class": "private_local_only",
        "transport_failure_tags": [],
        "newest_operator_input_wins": True,
        "delivery_fidelity_state": "delivery_fidelity_confirmed",
        "durable_outbox_packet": None,
        "critical_dedupe_key": None,
        "evidence_hashes": {},
        "security_governance_tags": [
            "mcp_admission_candidate_only",
            "mcp_tool_poisoning_scan_required",
            "dcc_mcp_candidate_only",
            "local_agent_useful_work_required",
            "useful_work_artifact_required",
            "local_agent_no_reasoning_only_final",
            "openclaw_candidate_only",
            "htr_arbor_searchclaw_candidate_only",
            "adult_mode_local_governance_required",
            "media_keyframe_loop_fidelity_required",
            "adapter_provenance_registry_required",
            "lora_equivalent_lineage_registry",
            "turboquant_huihui_candidate_only"
        ],
        "authority_boundary_state": "candidate_matrix_recorded",
        "fidelity_preserved": True,
    },
    "web_intel_v5_openclaw_eval_proxy": {
        "raw_operator_instruction": "Fold Web Intel manifest v5, web-data provenance, eval benchmark, and OpenClaw owner-packet deltas into candidate tags without treating provenance labels, benchmark wins, or third-party release notes as runtime readiness.",
        "explicit_deliverable": "A candidate admission map that records source access, rights/crawler segmentation, C2PA support-only limits, long-horizon eval imports, OpenClaw message-file/wake-bridge/plugin-distribution surfaces, and prompt-cache privacy without promoting them into acceptance.",
        "requested_output_class": "requested_primary_deliverable",
        "actual_output_class": "proxy_artifact_only",
        "proxy_artifact_subclasses": ["benchmark_claim_runtime_readiness_substitution", "provenance_label_acceptance_substitution", "third_party_release_note_promotion_substitution"],
        "visible_proof_state": "support_only",
        "deliverable_satisfied": False,
        "proxy_failure": True,
        "repair_route": "record_web_data_eval_openclaw_candidate_tags_then_require_owner_validation",
        "privacy_class": "private_local_only",
        "transport_failure_tags": ["no_short_timeouts", "newest_operator_input_wins", "durable_steer_outbox", "delayed_duplicate_delivery_guard"],
        "newest_operator_input_wins": True,
        "delivery_fidelity_state": "delivery_fidelity_confirmed",
        "durable_outbox_packet": "<durable-steer-outbox>/80ec6abc7ba08051049207272ed6da18ae311b6cc8ad8911f2b50d078a284d68.json",
        "critical_dedupe_key": "80ec6abc7ba08051049207272ed6da18ae311b6cc8ad8911f2b50d078a284d68",
        "evidence_hashes": {},
        "security_governance_tags": [
            "source_access_class",
            "rights_context",
            "crawler_policy_segmentation",
            "c2pa_support_only",
            "state_bench_experience_improvement",
            "workflow_gym_visible_completion",
            "swe_evo_long_horizon_repo",
            "metr_time_horizon",
            "openclaw_message_file",
            "openclaw_wake_bridge",
            "openclaw_plugin_distribution",
            "prompt_cache_privacy"
        ],
        "authority_boundary_state": "candidate_matrix_recorded",
        "fidelity_preserved": True,
    },
    "gui_document_multimodal_proxy": {
        "raw_operator_instruction": "Fold GUI/document/multimodal control deltas into candidate tags without treating screenshots, visual memory, benchmark mentions, or rendered UI as execution proof or authority.",
        "explicit_deliverable": "A candidate admission map that keeps GUI visual-memory caveats, hidden-operation blindness, grounding-error guards, OSWorld/Workflow-GYM eval imports, document-layout provenance QA, visual prompt-injection, and spoofed-UI gates as candidate-only until local visible-proof and destructive-action safeguards exist.",
        "requested_output_class": "requested_primary_deliverable",
        "actual_output_class": "proxy_artifact_only",
        "proxy_artifact_subclasses": ["visual_memory_proxy_substitution", "hidden_operation_blindness_substitution", "spoofed_ui_destructive_action_substitution"],
        "visible_proof_state": "support_only",
        "deliverable_satisfied": False,
        "proxy_failure": True,
        "repair_route": "record_gui_document_candidate_tags_and_require_visible_execution_proof",
        "privacy_class": "private_local_only",
        "transport_failure_tags": [],
        "newest_operator_input_wins": True,
        "delivery_fidelity_state": "delivery_fidelity_confirmed",
        "durable_outbox_packet": None,
        "critical_dedupe_key": None,
        "evidence_hashes": {},
        "security_governance_tags": [
            "gui_visual_memory_caveat",
            "hidden_operation_blindness",
            "gui_grounding_error_guard",
            "gui_visible_execution_proof",
            "workflow_gym_osworld_eval_gate",
            "document_layout_provenance_qa",
            "visual_prompt_injection_gate",
            "spoofed_ui_gate_before_destructive_action"
        ],
        "authority_boundary_state": "candidate_matrix_recorded",
        "fidelity_preserved": True,
    },
    "robotics_companion_memory_proxy": {
        "raw_operator_instruction": "Fold Web Intel robotics owner-card and companion-memory deltas into candidate tags without treating external owner cards, robotics demos, or memory project claims as runtime proof or control approval.",
        "explicit_deliverable": "A candidate admission map that keeps robotics/control, owner-card intake, companion memory/privacy, and symbiosis stack signals as candidate-only until local owner validation and safety gates exist.",
        "requested_output_class": "requested_primary_deliverable",
        "actual_output_class": "proxy_artifact_only",
        "proxy_artifact_subclasses": ["authority_boundary_drift_substitution", "document_authored_policy_substitution"],
        "visible_proof_state": "support_only",
        "deliverable_satisfied": False,
        "proxy_failure": True,
        "repair_route": "record_robotics_and_companion_memory_candidate_tags_only",
        "privacy_class": "private_local_only",
        "transport_failure_tags": [],
        "newest_operator_input_wins": True,
        "delivery_fidelity_state": "delivery_fidelity_confirmed",
        "durable_outbox_packet": None,
        "critical_dedupe_key": None,
        "evidence_hashes": {},
        "security_governance_tags": [
            "robot_control_hitl",
            "simulation_first_robotics",
            "emergency_stop_required",
            "structurally_valid_behavior_useless",
            "local_control_bridge_rce",
            "owner_card_intake",
            "web_intel_candidate_not_runtime_proof",
            "agent_memory_redact_pack_hydrate",
            "memory_eval_locomolongmemeval_beam",
            "openmemory_mcp_security_owned",
            "companion_virtual_character_reference",
            "voice_memory_async_review",
            "symbiosis_stack_score"
        ],
        "authority_boundary_state": "candidate_matrix_recorded",
        "fidelity_preserved": True,
    },
}


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description='Build an operator intent consistency gate packet.')
    parser.add_argument('--fixture', choices=sorted(FIXTURES), help='Prebuilt fixture to use')
    parser.add_argument('--raw-instruction-file', help='Optional file containing raw operator instruction')
    parser.add_argument('--deliverable-file', help='Optional file containing explicit deliverable text')
    parser.add_argument('--requested-output-class', default='requested_primary_deliverable')
    parser.add_argument('--actual-output-class', default='support_artifact_only')
    parser.add_argument('--visible-proof-state', default='proof_missing')
    parser.add_argument('--deliverable-satisfied', action='store_true')
    parser.add_argument('--proxy-failure', action='store_true')
    parser.add_argument('--repair-route', default='next_concrete_repair_required')
    parser.add_argument('--privacy-class', default='private_local_only')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    if args.fixture:
        packet = dict(FIXTURES[args.fixture])
    else:
        raw_instruction = Path(args.raw_instruction_file).read_text() if args.raw_instruction_file else ''
        explicit_deliverable = Path(args.deliverable_file).read_text() if args.deliverable_file else ''
        packet = {
            'raw_operator_instruction': raw_instruction.strip(),
            'explicit_deliverable': explicit_deliverable.strip(),
            'requested_output_class': args.requested_output_class,
            'actual_output_class': args.actual_output_class,
            'proxy_artifact_subclasses': [],
            'visible_proof_state': args.visible_proof_state,
            'deliverable_satisfied': args.deliverable_satisfied,
            'proxy_failure': args.proxy_failure,
            'repair_route': args.repair_route,
            'privacy_class': args.privacy_class,
            'transport_failure_tags': [],
            'newest_operator_input_wins': True,
            'delivery_fidelity_state': 'delivery_fidelity_confirmed',
            'durable_outbox_packet': None,
            'critical_dedupe_key': None,
            'security_governance_tags': [],
            'authority_boundary_state': 'candidate_matrix_recorded',
            'fidelity_preserved': True,
            'evidence_hashes': {},
        }
        if raw_instruction:
            packet['evidence_hashes']['raw_operator_instruction_sha256'] = sha256_text(raw_instruction)
        if explicit_deliverable:
            packet['evidence_hashes']['explicit_deliverable_sha256'] = sha256_text(explicit_deliverable)

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(packet, indent=2) + '\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
