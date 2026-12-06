#!/usr/bin/env python3
"""Audit workshop-owned tool leases and optional persistent MCP lab evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from skill_arbiter.tool_workshop import (  # noqa: E402
    audit_runtime_snapshot,
    validate_persistent_mcp_lab_receipt,
    validate_workshop_registry,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, action="append", default=[])
    parser.add_argument("--receipt-sha256", action="append", default=[])
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--registry-only", action="store_true")
    parser.add_argument("--json-out", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.registry_only and (args.receipt or args.snapshot):
        print("error: --registry-only cannot be combined with receipt or snapshot", file=sys.stderr)
        return 2
    if not args.registry_only and not args.receipt:
        print("error: at least one --receipt is required unless --registry-only is used", file=sys.stderr)
        return 2
    if len(args.receipt_sha256) > len(args.receipt):
        print("error: more receipt hashes than receipts", file=sys.stderr)
        return 2
    try:
        registry_payload = json.loads(args.registry.read_text(encoding="utf-8"))
        registry = validate_workshop_registry(args.registry)
        profile = (
            registry_payload.get("evidence_profile")
            if isinstance(registry_payload.get("evidence_profile"), dict)
            else {}
        )
        required_families = profile.get("required_families", [])
        required_checkpoints = tuple(profile.get("required_checkpoints", [1, 12, 50]))
        hashes_required = profile.get("receipt_hash_must_be_supplied_at_validation") is True
        if hashes_required and len(args.receipt_sha256) != len(args.receipt):
            print("error: exactly one receipt hash is required per receipt", file=sys.stderr)
            return 2
        if hashes_required and any(not re.fullmatch(r"[0-9A-Fa-f]{64}", value or "") for value in args.receipt_sha256):
            print("error: each required receipt hash must be 64 hexadecimal characters", file=sys.stderr)
            return 2
        receipts = []
        for index, receipt in enumerate(args.receipt):
            expected = args.receipt_sha256[index] if index < len(args.receipt_sha256) else ""
            receipts.append(
                validate_persistent_mcp_lab_receipt(
                    receipt,
                    expected_sha256=expected,
                    required_families=required_families,
                    required_checkpoints=required_checkpoints,
                )
            )
        snapshot = None
        if args.snapshot:
            snapshot_payload = json.loads(args.snapshot.read_text(encoding="utf-8"))
            snapshot = audit_runtime_snapshot(registry_payload, snapshot_payload)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    passed = registry["passed"] and all(row["passed"] for row in receipts)
    if snapshot is not None:
        passed = passed and snapshot["passed"]
    payload = {
        "schema": "starframe.village_tool_workshop_audit.v1",
        "passed": passed,
        "registry": registry,
        "receipts": receipts,
        "snapshot": snapshot,
        "non_actions": [
            "runtime_not_activated",
            "vscode_worker_not_restarted",
            "live_codex_not_restarted",
            "public_action_not_performed",
        ],
    }
    rendered = json.dumps(payload, indent=2, ensure_ascii=True) + "\n"
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
