#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

FIXTURES = {
    "benchmark_claim_only": {
        "raw_operator_instruction": "Prove the desktop workflow actually finished and produced the final visible artifact.",
        "workflow_class": "desktop_gui",
        "visible_completion_target": "operator can see and use the finished workflow result",
        "time_horizon_class": "multi_step_long",
        "useful_work_artifact": "",
        "actual_output_class": "support_artifact_only",
        "visible_proof_state": "support_only",
        "workflow_gym_visible_completion": False,
        "state_bench_experience_improvement": True,
        "swe_evo_long_horizon_repo": True,
        "metr_time_horizon": "multi_step_long",
        "candidate_only": True,
        "completion_passed": False,
        "repair_route": "continue until final visible artifact or exact blocker"
    }
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a workflow visible completion packet.")
    parser.add_argument("--fixture", choices=sorted(FIXTURES), required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(FIXTURES[args.fixture], indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
