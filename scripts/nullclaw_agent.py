#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
from typing import Any

import psutil

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from skill_arbiter.agent_server import run_agent
from skill_arbiter.paths import DEFAULT_AGENT_HOST, DEFAULT_AGENT_PORT


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MAX_LIFETIME_SECONDS = 24 * 60 * 60
LEASE_STARTUP_GRACE_SECONDS = 30.0
LEASE_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
TRUSTED_LEASE_ROOT = (
    REPO_ROOT / "apps" / "nullclaw-desktop" / "runtime" / "agent-leases"
).resolve()
ACTIVE_LEASE_STATES = {"starting", "running"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _reject_symlink_alias(path: Path) -> None:
    for candidate in (path, *path.parents):
        if candidate.exists() and candidate.is_symlink():
            raise OSError(f"refusing symlinked lifecycle path: {candidate}")


def _require_trusted_lifecycle_path(path: Path) -> Path:
    resolved = path.resolve()
    try:
        resolved.relative_to(TRUSTED_LEASE_ROOT)
    except ValueError as exc:
        raise OSError(f"lifecycle path escapes trusted runtime root: {resolved}") from exc
    _reject_symlink_alias(path)
    return resolved


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    _require_trusted_lifecycle_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w",
        encoding="utf-8",
        dir=path.parent,
        prefix=f".{path.name}.",
        suffix=".tmp",
        delete=False,
    ) as stream:
        temp_path = Path(stream.name)
        json.dump(payload, stream, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    try:
        os.replace(temp_path, path)
    finally:
        temp_path.unlink(missing_ok=True)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_json(payload: object) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def validate_lease_id(lease_id: str) -> str:
    candidate = str(lease_id).strip()
    if not LEASE_ID_PATTERN.fullmatch(candidate):
        raise ValueError("lease_id must be a bounded filename-safe identifier")
    return candidate


def receipt_path_for(lease_path: Path, lease_id: str) -> Path:
    safe_lease_id = validate_lease_id(lease_id)
    receipts_dir = (lease_path.parent / "receipts").resolve()
    path = (receipts_dir / f"{safe_lease_id}-child-terminal.json").resolve()
    try:
        path.relative_to(receipts_dir)
    except ValueError as exc:
        raise ValueError("receipt path escaped its lease-local receipts directory") from exc
    return path


def capture_current_process_identity() -> dict[str, Any]:
    process = psutil.Process(os.getpid())
    with process.oneshot():
        executable = str(Path(process.exe()).resolve())
        command = process.cmdline()
        return {
            "pid": os.getpid(),
            "process_create_time": process.create_time(),
            "executable_path": executable,
            "executable_sha256": sha256_file(Path(executable)),
            "process_command_sha256": sha256_json(command),
            "script_path": str(Path(__file__).resolve()),
            "script_sha256": sha256_file(Path(__file__).resolve()),
        }


def lease_identity_issues(
    lease: dict[str, Any],
    identity: dict[str, Any],
    *,
    lease_path: Path | None = None,
    expected_host: str | None = None,
    expected_port: int | None = None,
) -> list[str]:
    issues: list[str] = []
    try:
        validate_lease_id(str(lease["lease_id"]))
    except (KeyError, TypeError, ValueError):
        issues.append("lease_id_invalid")
    try:
        if int(lease["pid"]) != int(identity["pid"]):
            issues.append("pid_mismatch")
    except (KeyError, TypeError, ValueError):
        issues.append("pid_invalid")
    try:
        if abs(float(lease["process_create_time"]) - float(identity["process_create_time"])) > 0.01:
            issues.append("creation_time_mismatch")
    except (KeyError, TypeError, ValueError):
        issues.append("creation_time_invalid")
    if os.path.normcase(str(lease.get("executable_path", ""))) != os.path.normcase(
        str(identity["executable_path"])
    ):
        issues.append("executable_path_mismatch")
    if lease.get("executable_sha256") != identity.get("executable_sha256"):
        issues.append("executable_fingerprint_mismatch")
    if lease.get("process_command_sha256") != identity.get("process_command_sha256"):
        issues.append("command_fingerprint_mismatch")
    script = lease.get("repo_script_identity")
    if not isinstance(script, dict):
        issues.append("script_identity_missing")
    else:
        if os.path.normcase(str(script.get("script_path", ""))) != os.path.normcase(
            str(identity["script_path"])
        ):
            issues.append("script_path_mismatch")
        if script.get("script_sha256") != identity.get("script_sha256"):
            issues.append("script_fingerprint_mismatch")
    if lease.get("state") not in ACTIVE_LEASE_STATES:
        issues.append("lease_state_inactive")
    if lease.get("expected_terminal_event") != "child-terminal":
        issues.append("terminal_event_mismatch")
    if not str(lease.get("owner_id", "")).strip():
        issues.append("owner_id_missing")
    if lease.get("task_or_lease_id") != lease.get("lease_id"):
        issues.append("task_or_lease_id_mismatch")
    if lease.get("lifetime_class") != "resident_detached":
        issues.append("lifetime_class_mismatch")
    if lease_path is not None:
        try:
            recorded_path = Path(str(lease.get("lease_path", ""))).resolve()
            if recorded_path != lease_path.resolve():
                issues.append("lease_path_mismatch")
        except (OSError, RuntimeError, ValueError):
            issues.append("lease_path_invalid")
    if expected_host is not None and lease.get("host") != expected_host:
        issues.append("host_mismatch")
    if expected_port is not None:
        try:
            if int(lease.get("port", -1)) != int(expected_port):
                issues.append("port_mismatch")
        except (TypeError, ValueError):
            issues.append("port_invalid")
    spec = lease.get("launch_spec")
    if not isinstance(spec, dict):
        issues.append("launch_spec_missing")
    else:
        if lease.get("launch_spec_sha256") != sha256_json(spec):
            issues.append("launch_spec_fingerprint_mismatch")
        if lease.get("command_or_executable_fingerprint") != lease.get("launch_spec_sha256"):
            issues.append("contract_fingerprint_mismatch")
    return issues


class ChildLifetimeGate:
    """Hard shelf life plus renewable, exact-identity owner lease."""

    def __init__(
        self,
        *,
        lease_path: Path | None,
        max_lifetime_seconds: float,
        startup_grace_seconds: float = LEASE_STARTUP_GRACE_SECONDS,
        expected_host: str | None = None,
        expected_port: int | None = None,
    ) -> None:
        self.lease_path = lease_path
        self.max_lifetime_seconds = max(60.0, float(max_lifetime_seconds))
        self.startup_grace_seconds = max(1.0, float(startup_grace_seconds))
        self.expected_host = expected_host
        self.expected_port = expected_port
        self.started_monotonic = time.monotonic()
        self.stop_reason = ""
        self.bound_lease_id = ""
        self.bound_owner_id = ""
        self.shelf_rotation_count = 0
        try:
            self.process_identity = capture_current_process_identity()
            self.identity_error = ""
        except (OSError, psutil.Error) as exc:
            self.process_identity = {}
            self.identity_error = f"{type(exc).__name__}: {exc}"

    def __call__(self) -> bool:
        elapsed = time.monotonic() - self.started_monotonic
        shelf_expired = elapsed >= self.max_lifetime_seconds
        if self.identity_error:
            self.stop_reason = "process_identity_unavailable"
            return False
        if self.lease_path is None:
            if shelf_expired:
                self.stop_reason = "maximum_shelf_life_expired"
                return False
            return True
        try:
            _require_trusted_lifecycle_path(self.lease_path)
            lease = json.loads(self.lease_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            if elapsed < self.startup_grace_seconds:
                return True
            self.stop_reason = "lease_unavailable_after_startup_grace"
            return False
        if not isinstance(lease, dict):
            self.stop_reason = "lease_payload_invalid"
            return False
        if lease.get("state") == "launch_pending" and elapsed < self.startup_grace_seconds:
            return True
        issues = lease_identity_issues(
            lease,
            self.process_identity,
            lease_path=self.lease_path,
            expected_host=self.expected_host,
            expected_port=self.expected_port,
        )
        if issues:
            self.stop_reason = f"lease_identity_mismatch:{issues[0]}"
            return False
        lease_id = str(lease["lease_id"])
        owner_id = str(lease["owner_id"])
        if self.bound_lease_id and lease_id != self.bound_lease_id:
            self.stop_reason = "lease_replaced"
            return False
        if self.bound_owner_id and owner_id != self.bound_owner_id:
            self.stop_reason = "lease_owner_changed_without_handoff"
            return False
        self.bound_lease_id = lease_id
        self.bound_owner_id = owner_id
        raw_expiry = str(lease.get("lease_expires_at", "")).strip()
        if not raw_expiry:
            self.stop_reason = "lease_expiration_missing"
            return False
        try:
            expiry = datetime.fromisoformat(raw_expiry.replace("Z", "+00:00"))
            if expiry.tzinfo is None:
                expiry = expiry.replace(tzinfo=timezone.utc)
        except ValueError:
            self.stop_reason = "lease_expiration_invalid"
            return False
        if datetime.now(timezone.utc) >= expiry.astimezone(timezone.utc):
            self.stop_reason = "renewable_lease_expired"
            return False
        if shelf_expired:
            # A live exact-owner lease is the handoff boundary for a resident
            # child.  The owner has renewed the lease, so rotate this gate's
            # local shelf window instead of silently dropping a healthy
            # resident between supervisor/ensure passes.  Identity and lease
            # expiry checks above remain mandatory on every invocation.
            self.started_monotonic = time.monotonic()
            self.shelf_rotation_count += 1
        return True


def persist_terminal_receipt(
    lease_path: Path | None,
    stop_reason: str,
    *,
    expected_identity: dict[str, Any] | None = None,
    expected_lease_id: str = "",
    expected_owner_id: str = "",
) -> Path | None:
    if lease_path is None:
        return None
    try:
        _require_trusted_lifecycle_path(lease_path)
        lease = json.loads(lease_path.read_text(encoding="utf-8"))
        if not isinstance(lease, dict):
            return None
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    observed_lease_id = str(lease.get("lease_id", ""))
    issues: list[str] = []
    try:
        validate_lease_id(observed_lease_id)
    except ValueError:
        issues.append("observed_lease_id_invalid")
    try:
        receipt_lease_id = validate_lease_id(expected_lease_id or observed_lease_id)
    except ValueError:
        receipt_lease_id = "unbound"
    if expected_identity:
        issues.extend(
            lease_identity_issues(
                lease,
                expected_identity,
                lease_path=lease_path,
            )
        )
    if expected_lease_id and observed_lease_id != expected_lease_id:
        issues.append("lease_id_changed_before_terminal_receipt")
    if expected_owner_id and str(lease.get("owner_id", "")) != expected_owner_id:
        issues.append("owner_changed_before_terminal_receipt")
    receipt = {
        "schema_version": lease.get("schema_version", 1),
        "event": "child-terminal",
        "recorded_at": utc_now(),
        "lease_id": receipt_lease_id,
        "pid": os.getpid(),
        "process_create_time": (expected_identity or {}).get("process_create_time"),
        "stop_reason": stop_reason,
        "lease_update_state": "identity_mismatch" if issues else "closed",
        "identity_issues": issues,
    }
    try:
        receipt_path = receipt_path_for(lease_path, receipt_lease_id)
        atomic_write_json(receipt_path, receipt)
        if not issues:
            lease["state"] = "child_terminal"
            lease["terminal_timestamp"] = receipt["recorded_at"]
            lease["stop_reason"] = stop_reason
            lease["terminal_receipt_path"] = str(receipt_path)
            atomic_write_json(lease_path, lease)
    except (OSError, TypeError, ValueError):
        return None
    return receipt_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the NullClaw local arbitration agent")
    parser.add_argument("--host", default=DEFAULT_AGENT_HOST, help="Loopback host")
    parser.add_argument("--port", type=int, default=DEFAULT_AGENT_PORT, help="Loopback port")
    parser.add_argument(
        "--max-lifetime-seconds",
        type=float,
        default=DEFAULT_MAX_LIFETIME_SECONDS,
        help="Hard maximum shelf life for this child process before self-termination",
    )
    parser.add_argument(
        "--lease-path",
        type=Path,
        default=None,
        help="Renewable exact-owner lease; missing or expired leases stop this child",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    lifetime = ChildLifetimeGate(
        lease_path=args.lease_path,
        max_lifetime_seconds=args.max_lifetime_seconds,
        expected_host=args.host,
        expected_port=args.port,
    )
    try:
        run_agent(
            host=args.host,
            port=args.port,
            continue_running=lifetime,
        )
    finally:
        reason = lifetime.stop_reason or "server_loop_stopped"
        persist_terminal_receipt(
            args.lease_path,
            reason,
            expected_identity=lifetime.process_identity,
            expected_lease_id=lifetime.bound_lease_id,
            expected_owner_id=lifetime.bound_owner_id,
        )
        print(f"nullclaw-agent terminal stop_reason={reason}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
