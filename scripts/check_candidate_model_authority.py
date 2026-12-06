#!/usr/bin/env python
"""Reject active candidate-skill text that restores stale model authority."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SURFACES = (
    "skill-candidates/shockwave-dashboard-ops/SKILL.md",
    "skill-candidates/media-image-batch-curation/SKILL.md",
    "skill-candidates/meta-harness-app-order-bootstrap/SKILL.md",
    "skill-candidates/meta-harness-four-app-alignment/SKILL.md",
    "skill-candidates/vrm-sandbox-startup-acceptance/SKILL.md",
    "skill-candidates/vrm-sandbox-startup-acceptance/agents/openai.yaml",
    "skill-candidates/local-compute-usage/SKILL.md",
    "skill-catalog.md",
    "references/skill-catalog.md",
)

FORBIDDEN = (
    ":1234` operator-only LM Studio surface",
    "never via `:1234`",
    "authoritative local model plane: `http://127.0.0.1:9000/v1`",
    "shim-first local model authority",
    "shim-first authority",
    "shim-first model routing",
)

errors: list[str] = []
for relative in SURFACES:
    path = ROOT / relative
    if not path.is_file():
        errors.append(f"missing_surface:{relative}")
        continue
    text = path.read_text(encoding="utf-8-sig")
    for stale in FORBIDDEN:
        if stale in text:
            errors.append(f"stale_model_authority:{relative}:{stale}")

media = (ROOT / "skill-candidates/media-image-batch-curation/SKILL.md").read_text(
    encoding="utf-8-sig"
)
if "http://127.0.0.1:1234/v1" not in media:
    errors.append("media_skill_missing_direct_lmstudio_authority")
if "http://127.0.0.1:19191/v1" not in media:
    errors.append("media_skill_missing_sccc_continuity_gateway")

shockwave = (ROOT / "skill-candidates/shockwave-dashboard-ops/SKILL.md").read_text(
    encoding="utf-8-sig"
)
if ":9000` MX3 device/DFP/perception/telemetry/RAG/compatibility support only" not in shockwave:
    errors.append("shockwave_skill_missing_mx3_support_boundary")

if errors:
    for error in errors:
        print(f"ERROR: {error}")
    raise SystemExit(1)

print("PASS: active candidate skills preserve :1234 model authority and typed support lanes")
