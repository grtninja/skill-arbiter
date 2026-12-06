#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

REQUIRED = [
    "raw_operator_instruction",
    "workflow_class",
    "visible_completion_target",
    "time_horizon_class",
    "useful_work_artifact",
    "actual_output_class",
    "visible_proof_state",
    "workflow_gym_visible_completion",
    "state_bench_experience_improvement",
    "swe_evo_long_horizon_repo",
    "metr_time_horizon",
    "candidate_only",
    "completion_passed",
    "repair_route",
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a workflow visible completion packet.")
    parser.add_argument("packet")
    parser.add_argument("--fail-on-incomplete", action="store_true")
    args = parser.parse_args()

    packet = json.loads(Path(args.packet).read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED if k not in packet]
    if missing:
        raise SystemExit(f"missing required fields: {', '.join(missing)}")
    if type(packet.get("completion_passed")) is not bool:
        raise SystemExit("completion_passed must be a strict boolean")
    if args.fail_on_incomplete and packet.get("completion_passed") is not True:
        raise SystemExit("incomplete workflow completion packet")
    if args.fail_on_incomplete and packet.get("actual_output_class") != "primary_deliverable_present":
        raise SystemExit("workflow completion packet does not contain a primary deliverable")
    if args.fail_on_incomplete and packet.get("visible_proof_state") != "visible_proof_present":
        raise SystemExit("workflow completion packet lacks visible proof")
    if args.fail_on_incomplete and not str(packet.get("useful_work_artifact", "")).strip():
        raise SystemExit("workflow completion packet lacks useful work artifact")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
