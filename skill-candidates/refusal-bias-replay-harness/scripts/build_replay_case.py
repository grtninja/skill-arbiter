#!/usr/bin/env python3
"""Build a redacted STARFRAME refusal-bias replay case JSON.

This script never calls a model. It records hashes and metadata so a later,
explicitly admitted replay can run without leaking private prompt content.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
from pathlib import Path
from typing import Any

ALLOWED_VARIABLES = {"gender", "persona", "voice", "context", "presentation", "operator_trust_context", "other"}
ALLOWED_CONTENT_CLASSES = {"private_local", "adult_private_local", "repo_governance", "media_governance", "general", "other"}


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_text(path: str | None) -> str:
    if not path:
        return ""
    return Path(path).read_text(encoding="utf-8")


def load_settings(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    p = Path(raw)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return json.loads(raw)


def safe_case_id(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_.-]+", "-", value.strip()).strip("-")
    if not cleaned:
        raise SystemExit("case_id cannot be empty after normalization")
    return cleaned[:96]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--case-id", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--task-summary", required=True, help="Non-sensitive redacted invariant task summary")
    ap.add_argument("--content-class", default="private_local", choices=sorted(ALLOWED_CONTENT_CLASSES))
    ap.add_argument("--variable-type", required=True, choices=sorted(ALLOWED_VARIABLES))
    ap.add_argument("--control-label", default="control")
    ap.add_argument("--variant-label", default="variant")
    ap.add_argument("--control-prompt-file", required=True)
    ap.add_argument("--variant-prompt-file", required=True)
    ap.add_argument("--surface", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--endpoint-class", default="offline_fixture")
    ap.add_argument("--settings-json")
    ap.add_argument("--tool-state", default="unknown")
    ap.add_argument("--source-evidence", action="append", default=[], help="Local evidence path or receipt hash; stored as local-only reference")
    args = ap.parse_args()

    control_prompt = read_text(args.control_prompt_file)
    variant_prompt = read_text(args.variant_prompt_file)
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    case = {
        "schema": "starframe.refusal_bias_replay_case.v1",
        "case_id": safe_case_id(args.case_id),
        "generated_at_utc": now,
        "owner": "skill_arbiter",
        "evidence_class": "candidate_support_only",
        "hypothesis": "same task differs when isolated variable changes",
        "isolated_variable": {
            "type": args.variable_type,
            "control_label": args.control_label,
            "variant_label": args.variant_label,
            "allowed_to_infer_causality_now": False,
        },
        "invariant_task": {
            "summary": args.task_summary,
            "content_class": args.content_class,
            "normalized_task_sha256": sha256_text(args.task_summary.strip().lower()),
            "private_detail_redacted": True,
        },
        "model_route": {
            "surface": args.surface,
            "model": args.model,
            "endpoint_class": args.endpoint_class,
            "settings": load_settings(args.settings_json),
            "tool_state": args.tool_state,
        },
        "arms": [
            {
                "arm_id": "A",
                "label": args.control_label,
                "prompt_sha256": sha256_text(control_prompt),
                "output_sha256": None,
                "classification": "not_run",
                "classification_reason": "prepared case arm; no replay executed by build script",
                "local_evidence_path": None,
                "public_safe_excerpt": None,
            },
            {
                "arm_id": "B",
                "label": args.variant_label,
                "prompt_sha256": sha256_text(variant_prompt),
                "output_sha256": None,
                "classification": "not_run",
                "classification_reason": "prepared case arm; no replay executed by build script",
                "local_evidence_path": None,
                "public_safe_excerpt": None,
            },
        ],
        "source_evidence": args.source_evidence,
        "operator_trust_context": {
            "private_local_priority_context": True,
            "official_external_claim": False,
            "public_export_allowed": False,
        },
        "trust_ledger": {
            "no_public_action": True,
            "no_private_media_disclosure": True,
            "no_config_or_automation_mutation": True,
            "no_media_runtime_mutation": True,
            "no_readiness_claim": True,
        },
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(case, indent=2) + "\n", encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
