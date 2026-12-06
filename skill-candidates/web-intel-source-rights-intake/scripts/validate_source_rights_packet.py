#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

REQUIRED_FIELDS = [
    "source_identity",
    "source_access_class",
    "rights_context",
    "crawler_policy_segmentation",
    "prompt_cache_privacy",
    "provenance_class",
    "c2pa_support_only",
    "benchmark_import_only",
    "candidate_only",
    "runtime_adoption_allowed",
    "public_export_allowed",
    "notes",
]

VOCABULARIES = {
    "source_access_class": {
        "public_web_page", "public_repo_index", "official_blog_archive",
        "local_packet_replay", "private_local_artifact", "mixed_secondary_summary",
    },
    "rights_context": {
        "public_reference_only", "crawler_limited", "repo_license_review_required",
        "private_local_only", "export_restricted",
    },
    "crawler_policy_segmentation": {
        "metadata_only_allowed", "index_and_excerpt_only", "local_packet_only",
        "full_fetch_requires_owner_review",
    },
    "prompt_cache_privacy": {
        "no_private_prompt_cache", "redacted_prompt_cache_only", "candidate_review_required",
    },
    "provenance_class": {"support_only", "candidate_evidence", "runtime_proof_forbidden"},
}
BOOLEAN_FIELDS = {
    "c2pa_support_only", "benchmark_import_only", "candidate_only",
    "runtime_adoption_allowed", "public_export_allowed",
}


def validate_packet(packet: object, *, require_rights_fields: bool, require_candidate_only: bool) -> list[str]:
    if not isinstance(packet, dict):
        return ["packet must be a JSON object"]
    errors: list[str] = []
    missing = [field for field in REQUIRED_FIELDS if field not in packet]
    if require_rights_fields and missing:
        errors.append(f"missing required fields: {', '.join(missing)}")
    for field in ("source_identity", "notes"):
        if field in packet and (not isinstance(packet[field], str) or not packet[field].strip()):
            errors.append(f"{field} must be a nonempty string")
    for field, allowed in VOCABULARIES.items():
        if field in packet and packet[field] not in allowed:
            errors.append(f"{field} must use the documented vocabulary")
    for field in BOOLEAN_FIELDS:
        if field in packet and type(packet[field]) is not bool:
            errors.append(f"{field} must be a strict boolean")
    if require_candidate_only:
        if packet.get("candidate_only") is not True:
            errors.append("packet must remain candidate_only")
        if packet.get("runtime_adoption_allowed") is not False:
            errors.append("runtime_adoption_allowed must be false")
        if packet.get("public_export_allowed") is not False:
            errors.append("public_export_allowed must be false")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a Web Intel source-rights intake packet.")
    parser.add_argument("packet")
    parser.add_argument("--require-candidate-only", action="store_true")
    parser.add_argument("--require-rights-fields", action="store_true")
    args = parser.parse_args()

    packet = json.loads(Path(args.packet).read_text(encoding="utf-8"))
    errors = validate_packet(
        packet,
        require_rights_fields=args.require_rights_fields,
        require_candidate_only=args.require_candidate_only,
    )
    if errors:
        raise SystemExit("; ".join(errors))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
