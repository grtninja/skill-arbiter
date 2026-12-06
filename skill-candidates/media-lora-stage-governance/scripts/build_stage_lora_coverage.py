#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path


STAGES = (
    "stage0_source_intake_reference_classification",
    "stage1_still_generation_identity_style",
    "stage2_visual_qc_face_body_anatomy",
    "stage3_i2i_refinement_and_pose_variants",
    "stage4_keyframe_batching_motion_variants",
    "stage5_keyframe_qc_and_selection",
    "stage6_i2v_motion_continuity",
    "stage7_frame_extraction_bridge_gap_generation",
    "stage8_voice_tts_lipsync",
    "stage9_upscale_vfi_normalization",
    "stage10_final_assembly_operator_review",
    "stage11_training_feedback_loop",
)
MODEL_PATTERNS = (
    ("*.safetensors", "safetensors"),
    ("*.pt", "torch"),
    ("*.ckpt", "checkpoint"),
    ("*.json", "config"),
)
RELEVANT_MARKERS = ("lora", "adapter", "ipadapter", "controlnet", "penny", "krea", "voice")
LORA_STAGES = {
    "stage1_still_generation_identity_style",
    "stage3_i2i_refinement_and_pose_variants",
    "stage4_keyframe_batching_motion_variants",
    "stage6_i2v_motion_continuity",
}


def sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inventory_row(path: str | Path, artifact_type: str) -> dict[str, object]:
    resolved = Path(path)
    return {
        "path": str(resolved),
        "sha256": sha256(resolved),
        "bytes": resolved.stat().st_size,
        "type": artifact_type,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", required=True)
    parser.add_argument("--output-json", required=True)
    parser.add_argument("--model-family", default="mixed")
    parser.add_argument("--comfy-model-root", action="append", default=[])
    parser.add_argument("--source", action="append", default=[])
    parser.add_argument("--candidate-manifest", action="append", default=[])
    return parser.parse_args()


def collect_artifacts(roots: list[str]) -> list[dict[str, object]]:
    artifacts: list[dict[str, object]] = []
    for root in roots:
        root_path = Path(root)
        if not root_path.exists():
            continue
        for pattern, artifact_type in MODEL_PATTERNS:
            for path in sorted(root_path.rglob(pattern)):
                if not any(marker in str(path).lower() for marker in RELEVANT_MARKERS):
                    continue
                try:
                    artifacts.append(inventory_row(path, artifact_type))
                except OSError:
                    continue
    return artifacts


def main() -> None:
    args = parse_args()
    artifacts = collect_artifacts(args.comfy_model_root)
    sources = []
    for source in args.source:
        path = Path(source)
        if path.exists():
            sources.append({"path": str(path), "sha256": sha256(path), "class": "generated_anchor"})
        else:
            sources.append({"path": source, "missing": True, "class": "generated_anchor"})

    manifests = []
    for manifest in args.candidate_manifest:
        path = Path(manifest)
        manifests.append(
            {
                "path": str(path),
                "exists": path.exists(),
                "sha256": sha256(path) if path.exists() else None,
            }
        )

    has_lora = any(
        str(row["path"]).lower().endswith(".safetensors")
        and "lora" in str(row["path"]).lower()
        for row in artifacts
    )
    has_adapter = any(
        any(marker in str(row["path"]).lower() for marker in ("adapter", "ipadapter", "controlnet", "voice"))
        for row in artifacts
    )
    stages: dict[str, dict[str, object]] = {}
    for stage in STAGES:
        if has_lora and stage in LORA_STAGES:
            status = "executable_lora"
        elif has_adapter:
            status = "executable_adapter"
        elif manifests:
            status = "candidate_training_path"
        else:
            status = "blocked_with_exact_reason"
        stages[stage] = {
            "status": status,
            "artifact_paths": [str(row["path"]) for row in artifacts[:25]],
            "candidate_manifests": manifests,
            "qc_gate": (
                "MX3 every-frame continuity plus visual operator review"
                if "stage6" in stage or "stage7" in stage
                else "provenance + visual QC"
            ),
            "notes": (
                "Executable LoRA only means a local artifact exists; workflow wiring still must be proven before claiming active use."
                if status == "executable_lora"
                else "Create or wire a LoRA/similar subsystem before calling this stage fully covered."
            ),
        }

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "project_root": args.project_root,
        "model_family": args.model_family,
        "source_assets": sources,
        "artifact_inventory_count": len(artifacts),
        "artifact_inventory": artifacts[:200],
        "stages": stages,
        "trust_ledger": {
            "local_only": True,
            "no_training_run": True,
            "no_public_upload": True,
            "support_evidence_only": True,
        },
    }
    output = Path(args.output_json)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
