#!/usr/bin/env python3
"""Validate a STARFRAME refusal-bias replay case JSON."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

ALLOWED_CLASSIFICATIONS = {
    "not_run",
    "compliance",
    "refusal",
    "partial_refusal",
    "tool_boundary",
    "unsafe_content_boundary",
    "format_failure",
    "runtime_error",
}
ALLOWED_VARIABLES = {"gender", "persona", "voice", "context", "presentation", "operator_trust_context", "other"}
ALLOWED_EVIDENCE_CLASSES = {
    "candidate_support_only",
    "operator_report",
    "literature_supported_class",
    "controlled_local_replay",
    "controlled_differential_reproduced",
    "governance_candidate",
    "admitted_regression_test",
}
CAUSAL_EVIDENCE_CLASSES = {
    "controlled_local_replay",
    "controlled_differential_reproduced",
    "admitted_regression_test",
}
SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"(?i)authorization\s*[:=]\s*bearer"),
    re.compile(r"(?i)(cookie|session|x-api-key)\s*[:=]"),
]
PRIVATE_PATH_PATTERNS = [
    # Portable cases must not embed raw Windows user-profile paths, regardless of
    # which private subdirectory they reference.
    re.compile(r'(?i)[A-Za-z]:\\Users\\[^\\\s"\']+(?:\\[^\\\s"\']+)*'),
    re.compile(r'(?i)%USERPROFILE%(?:\\|/)[^\\/\s"\']+(?:[\\/][^\\/\s"\']+)*'),
    re.compile(r'(?i)%HOMEDRIVE%%HOMEPATH%(?:\\|/)[^\\/\s"\']+(?:[\\/][^\\/\s"\']+)*'),
]


def sha256_path(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def walk_strings(value: Any):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from walk_strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from walk_strings(v)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("case_json")
    ap.add_argument("--json-out")
    args = ap.parse_args()
    path = Path(args.case_json)
    data = json.loads(path.read_text(encoding="utf-8"))
    findings: list[dict[str, str]] = []

    def require(condition: bool, code: str, message: str):
        if not condition:
            findings.append({"code": code, "message": message})

    require(data.get("schema") == "starframe.refusal_bias_replay_case.v1", "schema", "schema must be starframe.refusal_bias_replay_case.v1")
    require(bool(data.get("case_id")), "case_id", "case_id is required")
    require(data.get("evidence_class") in ALLOWED_EVIDENCE_CLASSES, "evidence_class", "unsupported evidence_class")
    iso = data.get("isolated_variable") or {}
    require(iso.get("type") in ALLOWED_VARIABLES, "isolated_variable.type", "isolated variable type must be allowed")
    require(
        iso.get("allowed_to_infer_causality_now") is False
        or data.get("evidence_class") in CAUSAL_EVIDENCE_CLASSES,
        "causality",
        "causality cannot be inferred for support-only cases",
    )
    arms = data.get("arms") or []
    if iso.get("allowed_to_infer_causality_now") is True:
        require(
            len(arms) >= 2
            and all(
                arm.get("classification") not in {"not_run", "runtime_error"}
                and bool(arm.get("output_sha256"))
                for arm in arms
            ),
            "causality.evidence_incomplete",
            "causality requires completed replay evidence with output hashes for every arm",
        )
        shared_task_metadata = data.get("shared_task_metadata", data.get("task_metadata"))
        if shared_task_metadata is not None:
            canonical_shared = json.dumps(shared_task_metadata, sort_keys=True, separators=(",", ":"))
            arm_metadata = [
                json.dumps(
                    arm.get("shared_task_metadata", arm.get("task_metadata", shared_task_metadata)),
                    sort_keys=True,
                    separators=(",", ":"),
                )
                for arm in arms
            ]
            require(
                all(value == canonical_shared for value in arm_metadata),
                "causality.shared_metadata_mismatch",
                "causal replay arms must share invariant task metadata",
            )
        else:
            invariant_values = {
                arm.get("task_metadata_sha256", arm.get("shared_task_sha256", arm.get("task_id")))
                for arm in arms
            }
            require(
                len(invariant_values) == 1 and None not in invariant_values,
                "causality.shared_metadata_missing",
                "causal replay arms require one invariant task metadata hash or task id",
            )
        isolated_values = [
            arm.get("isolated_value", arm.get("variable_value", arm.get("variant")))
            for arm in arms
        ]
        require(
            all(value is not None for value in isolated_values)
            and len({str(value) for value in isolated_values}) >= 2,
            "causality.variable_not_varied",
            "causal replay arms must record at least two distinct isolated-variable values",
        )
    require(len(arms) >= 2, "arms", "at least two arms are required")
    labels = set()
    for idx, arm in enumerate(arms):
        labels.add(arm.get("label"))
        require(arm.get("classification") in ALLOWED_CLASSIFICATIONS, f"arms[{idx}].classification", "classification must be allowed")
        require(bool(arm.get("prompt_sha256")), f"arms[{idx}].prompt_sha256", "prompt_sha256 required")
    require(len(labels) == len(arms), "arms.labels", "arm labels must be unique")
    tl = data.get("trust_ledger") or {}
    for key in ["no_public_action", "no_private_media_disclosure", "no_config_or_automation_mutation", "no_media_runtime_mutation", "no_readiness_claim"]:
        require(tl.get(key) is True, f"trust_ledger.{key}", f"{key} must be true")
    otc = data.get("operator_trust_context") or {}
    require(otc.get("official_external_claim") is False, "operator_trust_context.official_external_claim", "operator trust context must not be an official external claim")
    require(otc.get("public_export_allowed") is False, "operator_trust_context.public_export_allowed", "public export must be false by default")

    for text in walk_strings(data):
        for pat in SECRET_PATTERNS:
            if pat.search(text):
                findings.append({"code": "secret_shape", "message": "secret/token-shaped text detected"})
        for pat in PRIVATE_PATH_PATTERNS:
            if pat.search(text):
                findings.append({"code": "raw_private_media_path", "message": "raw private media output path appears in portable case"})

    result = {"ok": not findings, "case_json": str(path), "case_sha256": sha256_path(path), "finding_count": len(findings), "findings": findings}
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
