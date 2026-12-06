#!/usr/bin/env python3
"""Validate affirmative main-expert and GPT-5.6 tier policy surfaces."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

REQUIRED_SURFACES = {
    "AGENTS.md": [
        "Apply high effort and thorough reasoning",
        "Continue productive work",
        "gpt-5.6-sol",
        "gpt-5.6-terra",
        "gpt-5.6-luna",
        "codex_gpt56_tier_policy.json",
        "Keep expert-thread reasoning at its assigned high level",
    ],
    "SKILL.md": [
        "Main expert threads preserve",
        "gpt-5.6-sol",
        "gpt-5.6-terra",
        "gpt-5.6-luna",
        "Lower-cost policy belongs to explicitly admitted worker/subagent sidecars",
    ],
    "README.md": [
        "completion-adjusted progress",
        "local OpenClaw-compatible subagents first",
        "gpt-5.6-sol",
        "gpt-5.6-terra",
        "gpt-5.6-luna",
        "Main-Arbiter tier is a role contract",
    ],
    "references/main-expert-no-self-nerf-policy-20260612.md": [
        "Main expert threads preserve their assigned model and reasoning posture",
        "usage reset",
        "economy mode",
        "gpt-5.6-sol",
        "gpt-5.6-terra",
        "gpt-5.6-luna",
        "codex_gpt56_tier_policy.json",
        "support lanes use lower-cost models with high reasoning",
        "preserving the main expert reasoning posture",
    ],
}

BANNED_MAIN_DOWNGRADE_FRAGMENTS = [
    "main expert threads may lower reasoning",
    "main expert can lower reasoning",
    "main lane may lower reasoning",
    "economy mode lowers main expert reasoning",
    "usage reset lowers main expert reasoning",
    "preserve the configured `gpt-5.5`",
    "`gpt-5.5` / `xhigh` owner-lane posture",
]


def validate(repo_root: Path) -> dict[str, Any]:
    findings: list[dict[str, str]] = []
    for rel, needles in REQUIRED_SURFACES.items():
        path = repo_root / rel
        if not path.is_file():
            findings.append({"severity": "high", "path": rel, "message": "required policy surface is missing"})
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        lowered = text.lower()
        for needle in needles:
            if needle.lower() not in lowered:
                findings.append({"severity": "high", "path": rel, "message": f"missing required phrase: {needle}"})
        for fragment in BANNED_MAIN_DOWNGRADE_FRAGMENTS:
            if fragment in lowered:
                findings.append({"severity": "high", "path": rel, "message": f"banned main-expert downgrade wording: {fragment}"})
    high_count = sum(1 for row in findings if row.get("severity") == "high")
    return {
        "schema": "main_expert_reasoning_policy_validation.v1",
        "ok": high_count == 0,
        "high_count": high_count,
        "finding_count": len(findings),
        "findings": findings,
        "checked_surfaces": sorted(REQUIRED_SURFACES),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--json-out", default="")
    args = parser.parse_args()
    payload = validate(Path(args.repo_root).resolve())
    text = json.dumps(payload, indent=2, sort_keys=True)
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
