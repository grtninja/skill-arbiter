#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any
from urllib import error, request
import uuid

import psutil

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from skill_arbiter.paths import DEFAULT_AGENT_HOST, DEFAULT_AGENT_PORT, windows_no_window_subprocess_kwargs
from skill_arbiter.process_job import (
    JobObjectError,
    create_job_for_pid,
    job_name_for_lease,
    job_ownership_supported,
    open_job,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SESSION = "skill-arbiter-private-agent"
LEASE_SCHEMA_VERSION = 1
DEFAULT_CLEANUP_WAIT_SECONDS = 5.0
DEFAULT_CHILD_SHELF_LIFE_SECONDS = 24 * 60 * 60
LEASE_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
TMUX_SESSION_ID_PATTERN = re.compile(r"^\$[0-9]+$")
TRUSTED_LEASE_ROOT = (
    REPO_ROOT / "apps" / "nullclaw-desktop" / "runtime" / "agent-leases"
).resolve()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def lease_expiration(seconds: float = DEFAULT_CHILD_SHELF_LIFE_SECONDS) -> str:
    bounded_seconds = max(60.0, float(seconds))
    return (datetime.now(timezone.utc) + timedelta(seconds=bounded_seconds)).isoformat()


def renew_lease_expiration(lease: dict[str, Any]) -> None:
    try:
        shelf_life = max(60.0, float(lease.get("shelf_life_seconds", DEFAULT_CHILD_SHELF_LIFE_SECONDS)))
    except (TypeError, ValueError) as exc:
        raise ValueError("lease shelf life is invalid") from exc
    expires_at = lease_expiration(shelf_life)
    lease["shelf_life_seconds"] = shelf_life
    lease["lease_renewed_at"] = utc_now()
    lease["lease_expires_at"] = expires_at
    lease["shelf_life_seconds_or_expires_at"] = expires_at


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_json(payload: object) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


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


def endpoint_token(host: str, port: int) -> str:
    host_token = "".join(ch if ch.isalnum() else "-" for ch in host).strip("-") or "host"
    return f"{host_token}-{int(port)}"


def default_lease_path(host: str, port: int) -> Path:
    return REPO_ROOT / "apps" / "nullclaw-desktop" / "runtime" / "agent-leases" / f"{endpoint_token(host, port)}.json"


def validate_lease_id(lease_id: str) -> str:
    candidate = str(lease_id).strip()
    if not LEASE_ID_PATTERN.fullmatch(candidate):
        raise ValueError("lease_id must be a bounded filename-safe identifier")
    return candidate


def receipt_path_for(lease_path: Path, lease_id: str, event: str) -> Path:
    safe_lease_id = validate_lease_id(lease_id)
    safe_event = "".join(ch if ch.isalnum() else "-" for ch in event).strip("-") or "event"
    receipts_dir = (lease_path.parent / "receipts").resolve()
    path = (receipts_dir / f"{safe_lease_id}-{safe_event}.json").resolve()
    try:
        path.relative_to(receipts_dir)
    except ValueError as exc:
        raise ValueError("receipt path escaped its lease-local receipts directory") from exc
    return path


def start_claim_path_for(lease_path: Path) -> Path:
    return lease_path.parent / f".{lease_path.name}.start-claim"


def launch_command(
    host: str,
    port: int,
    *,
    lease_path: Path | None = None,
    shelf_life_seconds: float = DEFAULT_CHILD_SHELF_LIFE_SECONDS,
) -> list[str]:
    command = [
        sys.executable,
        "scripts/nullclaw_agent.py",
        "--host",
        host,
        "--port",
        str(int(port)),
        "--max-lifetime-seconds",
        str(int(max(60.0, float(shelf_life_seconds)))),
    ]
    if lease_path is not None:
        command.extend(["--lease-path", str(lease_path)])
    return command


def launch_spec(
    host: str,
    port: int,
    *,
    lease_path: Path | None = None,
    shelf_life_seconds: float = DEFAULT_CHILD_SHELF_LIFE_SECONDS,
) -> dict[str, Any]:
    executable = Path(sys.executable).resolve()
    script = (REPO_ROOT / "scripts" / "nullclaw_agent.py").resolve()
    bounded_shelf_life = max(60.0, float(shelf_life_seconds))
    return {
        "executable_path": str(executable),
        "executable_sha256": sha256_file(executable),
        "script_path": str(script),
        "script_sha256": sha256_file(script),
        "repo_root": str(REPO_ROOT.resolve()),
        "host": host,
        "port": int(port),
        "lease_path": str(lease_path) if lease_path is not None else "",
        "shelf_life_seconds": bounded_shelf_life,
        "command": launch_command(
            host,
            port,
            lease_path=lease_path,
            shelf_life_seconds=bounded_shelf_life,
        ),
        "intended_lifetime": "resident_detached",
    }


def owner_task_id(explicit: str | None = None) -> str:
    if explicit:
        return explicit
    configured_owner = os.environ.get("SKILL_ARBITER_OWNER_TASK_ID", "").strip()
    if configured_owner:
        return configured_owner
    # This is a resident service, so its default owner is the stable supervisor
    # role rather than whichever short-lived Codex process happens to probe it.
    return "skill-arbiter:nullclaw-supervisor"


def build_pending_lease(
    host: str,
    port: int,
    *,
    lease_path: Path,
    owner_id: str | None,
    spec: dict[str, Any],
    start_mode: str,
) -> dict[str, Any]:
    """Create one fail-closed pre-spawn record for every detached launch route."""

    resolved_owner = owner_task_id(owner_id)
    lease_id = str(uuid.uuid4())
    expires_at = lease_expiration(DEFAULT_CHILD_SHELF_LIFE_SECONDS)
    spec_fingerprint = sha256_json(spec)
    return {
        "schema_version": LEASE_SCHEMA_VERSION,
        "lease_id": lease_id,
        "owner_task_id": resolved_owner,
        "owner_id": resolved_owner,
        "task_or_lease_id": lease_id,
        "host": host,
        "port": int(port),
        "launch_spec": spec,
        "launch_spec_sha256": spec_fingerprint,
        "command_or_executable_fingerprint": spec_fingerprint,
        "launch_timestamp": utc_now(),
        "intended_lifetime": "resident_detached",
        "lifetime_class": "resident_detached",
        "start_mode": start_mode,
        "lease_path": str(lease_path),
        "shelf_life_seconds": float(DEFAULT_CHILD_SHELF_LIFE_SECONDS),
        "lease_expires_at": expires_at,
        "shelf_life_seconds_or_expires_at": expires_at,
        "expected_terminal_event": "child-terminal",
        "stop_reason": "lease_expired_or_owner_cleanup",
        "next_skill": "",
        "descendant_ownership": "exact_process_tree_from_recorded_root",
        "heartbeat_or_bounded_observation": "renewable_lease_checked_each_second",
        "state": "launch_pending",
    }


def read_lease(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    try:
        _require_trusted_lifecycle_path(path)
    except OSError as exc:
        return None, f"invalid lease {path}: {exc}"
    if not path.exists():
        return None, None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"invalid lease {path}: {exc}"
    if not isinstance(payload, dict) or payload.get("schema_version") != LEASE_SCHEMA_VERSION:
        return None, f"invalid lease schema in {path}"
    try:
        validate_lease_id(str(payload["lease_id"]))
    except (KeyError, TypeError, ValueError) as exc:
        return None, f"invalid lease id in {path}: {exc}"
    return payload, None


def process_snapshot_from_process(process: psutil.Process) -> dict[str, Any]:
    with process.oneshot():
        executable = str(Path(process.exe()).resolve())
        command = process.cmdline()
        return {
            "pid": process.pid,
            "create_time": process.create_time(),
            "executable_path": executable,
            "executable_sha256": sha256_file(Path(executable)),
            "command": command,
            "command_sha256": sha256_json(command),
        }


def process_snapshot(pid: int) -> dict[str, Any]:
    return process_snapshot_from_process(psutil.Process(int(pid)))


WINDOWS_ERROR_ACCESS_DENIED = 5
WINDOWS_ERROR_INVALID_PARAMETER = 87


def _raise_windows_open_process_error(pid: int, error_code: int) -> None:
    """Map only a confirmed nonexistent PID to process absence."""

    code = int(error_code)
    if code == WINDOWS_ERROR_INVALID_PARAMETER:
        raise ProcessLookupError(int(pid))
    raise OSError(code, f"OpenProcess failed for PID {int(pid)} (Win32 error {code})")


class _WindowsStableProcessSignal:
    """Identity-bound Windows process handle used for both validation and signal."""

    PROCESS_TERMINATE = 0x0001
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    SYNCHRONIZE = 0x00100000
    WAIT_OBJECT_0 = 0x00000000
    WAIT_TIMEOUT = 0x00000102

    def __init__(self, pid: int, expected_create_time: float) -> None:
        import ctypes
        from ctypes import wintypes

        self.pid = int(pid)
        self.expected_create_time = float(expected_create_time)
        self._ctypes = ctypes
        self._wintypes = wintypes
        self._kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        access = self.PROCESS_TERMINATE | self.PROCESS_QUERY_LIMITED_INFORMATION | self.SYNCHRONIZE
        self._kernel32.OpenProcess.restype = wintypes.HANDLE
        self._handle = self._kernel32.OpenProcess(access, False, self.pid)
        if not self._handle:
            _raise_windows_open_process_error(self.pid, ctypes.get_last_error())
        creation = wintypes.FILETIME()
        exit_time = wintypes.FILETIME()
        kernel_time = wintypes.FILETIME()
        user_time = wintypes.FILETIME()
        if not self._kernel32.GetProcessTimes(
            self._handle,
            ctypes.byref(creation),
            ctypes.byref(exit_time),
            ctypes.byref(kernel_time),
            ctypes.byref(user_time),
        ):
            error = ctypes.WinError(ctypes.get_last_error())
            self.close()
            raise OSError(str(error))
        ticks = (int(creation.dwHighDateTime) << 32) | int(creation.dwLowDateTime)
        observed_create_time = (ticks / 10_000_000.0) - 11_644_473_600.0
        if abs(observed_create_time - self.expected_create_time) > 0.01:
            self.close()
            raise RuntimeError("stable Windows handle creation time does not match the owned process")

    def terminate(self) -> None:
        if not self._kernel32.TerminateProcess(self._handle, 1):
            error = self._ctypes.get_last_error()
            if error != 5:
                raise OSError(str(self._ctypes.WinError(error)))

    def kill(self) -> None:
        self.terminate()

    def wait(self, timeout: float) -> bool:
        milliseconds = max(0, min(0xFFFFFFFE, int(max(0.0, timeout) * 1000)))
        result = int(self._kernel32.WaitForSingleObject(self._handle, milliseconds))
        if result == self.WAIT_OBJECT_0:
            return True
        if result == self.WAIT_TIMEOUT:
            return False
        raise OSError(f"WaitForSingleObject failed with result {result}")

    def is_alive(self) -> bool:
        return not self.wait(0.0)

    def close(self) -> None:
        handle = getattr(self, "_handle", None)
        if handle:
            self._kernel32.CloseHandle(handle)
            self._handle = None


class _PidfdStableProcessSignal:
    """Identity-bound Linux/WSL pidfd used for both validation and signal."""

    def __init__(self, pid: int, expected_create_time: float) -> None:
        import signal

        if not hasattr(os, "pidfd_open") or not hasattr(signal, "pidfd_send_signal"):
            raise RuntimeError("pidfd identity-bound signaling is unavailable")
        self.pid = int(pid)
        self.expected_create_time = float(expected_create_time)
        try:
            self._fd = os.pidfd_open(self.pid, 0)
        except ProcessLookupError:
            raise
        try:
            observed_create_time = psutil.Process(self.pid).create_time()
        except psutil.NoSuchProcess as exc:
            self.close()
            raise ProcessLookupError(self.pid) from exc
        if abs(float(observed_create_time) - self.expected_create_time) > 0.01:
            self.close()
            raise RuntimeError("pidfd creation time does not match the owned process")

    def _send(self, signal_number: int) -> None:
        import signal

        try:
            signal.pidfd_send_signal(self._fd, signal_number)
        except ProcessLookupError:
            return

    def terminate(self) -> None:
        import signal

        self._send(signal.SIGTERM)

    def kill(self) -> None:
        import signal

        self._send(signal.SIGKILL)

    def wait(self, timeout: float) -> bool:
        import select

        readable, _writable, _errors = select.select([self._fd], [], [], max(0.0, timeout))
        return bool(readable)

    def is_alive(self) -> bool:
        return not self.wait(0.0)

    def close(self) -> None:
        fd = getattr(self, "_fd", None)
        if fd is not None:
            os.close(fd)
            self._fd = None


def open_stable_process_signal(pid: int, expected_create_time: float) -> Any:
    if os.name == "nt":
        return _WindowsStableProcessSignal(pid, expected_create_time)
    return _PidfdStableProcessSignal(pid, expected_create_time)


def acquire_start_claim(lease_path: Path, owner_id: str) -> dict[str, Any]:
    """Atomically serialize native reconcile/spawn across independent callers."""

    claim_path = start_claim_path_for(lease_path)
    claim_file = claim_path / "owner.json"
    claim_id = str(uuid.uuid4())
    for attempt in range(2):
        try:
            claim_path.mkdir(parents=True, exist_ok=False)
        except FileExistsError:
            # A creator may have made the directory immediately before writing
            # its identity. Treat that narrow window as busy, never stale.
            if not claim_file.exists():
                return {"ok": False, "state": "start_in_progress", "claim_path": str(claim_path)}
            try:
                existing = json.loads(claim_file.read_text(encoding="utf-8"))
                claim_pid = int(existing["pid"])
                claim_create_time = float(existing["process_create_time"])
                claim_executable = str(existing["executable_path"])
                claim_command_sha256 = str(existing["process_command_sha256"])
            except (KeyError, TypeError, ValueError, OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                return {
                    "ok": False,
                    "state": "start_claim_invalid",
                    "claim_path": str(claim_path),
                    "error": str(exc),
                }
            try:
                snapshot = process_snapshot(claim_pid)
            except psutil.ZombieProcess as exc:
                return {
                    "ok": False,
                    "state": "start_claim_inspection_failed",
                    "claim_path": str(claim_path),
                    "owner_task_id": existing.get("owner_task_id", ""),
                    "error": f"{type(exc).__name__}: {exc}",
                }
            except psutil.NoSuchProcess:
                snapshot = None
            except (psutil.Error, OSError) as exc:
                return {
                    "ok": False,
                    "state": "start_claim_inspection_failed",
                    "claim_path": str(claim_path),
                    "owner_task_id": existing.get("owner_task_id", ""),
                    "error": f"{type(exc).__name__}: {exc}",
                }
            if snapshot is not None:
                exact = bool(
                    abs(claim_create_time - float(snapshot["create_time"])) <= 0.01
                    and os.path.normcase(claim_executable) == os.path.normcase(snapshot["executable_path"])
                    and claim_command_sha256 == snapshot["command_sha256"]
                )
                if exact:
                    return {
                        "ok": False,
                        "state": "start_in_progress",
                        "claim_path": str(claim_path),
                        "owner_task_id": existing.get("owner_task_id", ""),
                    }
                return {
                    "ok": False,
                    "state": "start_claim_identity_mismatch",
                    "claim_path": str(claim_path),
                    "owner_task_id": existing.get("owner_task_id", ""),
                    "error": "claim PID exists but no longer matches the recorded owner identity",
                }
            # Only confirmed process absence authorizes removal of our private
            # claim artifact. Inspection denial and PID reuse stay fail-closed.
            try:
                claim_file.unlink()
                claim_path.rmdir()
            except OSError as exc:
                return {
                    "ok": False,
                    "state": "start_claim_invalid",
                    "claim_path": str(claim_path),
                    "error": str(exc),
                }
            if attempt == 0:
                continue
            return {"ok": False, "state": "start_claim_invalid", "claim_path": str(claim_path)}
        try:
            snapshot = process_snapshot(os.getpid())
        except (psutil.Error, OSError):
            claim_path.rmdir()
            raise
        payload = {
            "schema_version": LEASE_SCHEMA_VERSION,
            "claim_id": claim_id,
            "owner_task_id": owner_id,
            "pid": os.getpid(),
            "process_create_time": snapshot["create_time"],
            "executable_path": snapshot["executable_path"],
            "executable_sha256": snapshot["executable_sha256"],
            "process_command_sha256": snapshot["command_sha256"],
            "created_at": utc_now(),
        }
        try:
            atomic_write_json(claim_file, payload)
        except Exception:
            try:
                claim_file.unlink(missing_ok=True)
                claim_path.rmdir()
            finally:
                raise
        return {"ok": True, "state": "acquired", "claim_path": str(claim_path), "claim": payload}
    return {"ok": False, "state": "start_claim_invalid", "claim_path": str(claim_path)}

def release_start_claim(claim_result: dict[str, Any]) -> None:
    if not claim_result.get("ok"):
        return
    claim_path = Path(str(claim_result["claim_path"]))
    claim_file = claim_path / "owner.json"
    try:
        payload = json.loads(claim_file.read_text(encoding="utf-8"))
        if payload.get("claim_id") != claim_result.get("claim", {}).get("claim_id"):
            return
        claim_file.unlink()
        claim_path.rmdir()
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return


def lease_snapshot_issues(
    lease: dict[str, Any],
    snapshot: dict[str, Any],
    *,
    host: str,
    port: int,
) -> list[str]:
    issues: list[str] = []
    try:
        endpoint_matches = lease.get("host") == host and int(lease.get("port", -1)) == int(port)
    except (TypeError, ValueError):
        endpoint_matches = False
    if not endpoint_matches:
        issues.append("endpoint_mismatch")
    raw_lease_path = str(lease.get("lease_path", "")).strip()
    try:
        shelf_life_seconds = float(lease.get("shelf_life_seconds", DEFAULT_CHILD_SHELF_LIFE_SECONDS))
    except (TypeError, ValueError):
        shelf_life_seconds = float(DEFAULT_CHILD_SHELF_LIFE_SECONDS)
        issues.append("shelf_life_invalid")
    expected_spec = launch_spec(
        host,
        port,
        lease_path=Path(raw_lease_path) if raw_lease_path else None,
        shelf_life_seconds=shelf_life_seconds,
    )
    if lease.get("launch_spec_sha256") != sha256_json(expected_spec):
        issues.append("launch_spec_mismatch")
    try:
        create_time_matches = abs(float(lease["process_create_time"]) - float(snapshot["create_time"])) <= 0.01
    except (KeyError, TypeError, ValueError):
        create_time_matches = False
    if not create_time_matches:
        issues.append("creation_time_mismatch")
    if os.path.normcase(str(lease.get("executable_path", ""))) != os.path.normcase(str(snapshot["executable_path"])):
        issues.append("executable_path_mismatch")
    if lease.get("executable_sha256") != snapshot.get("executable_sha256"):
        issues.append("executable_fingerprint_mismatch")
    if lease.get("process_command_sha256") != snapshot.get("command_sha256"):
        issues.append("command_fingerprint_mismatch")
    return issues


def verify_lease_process(
    lease: dict[str, Any],
    *,
    host: str,
    port: int,
) -> tuple[bool, list[str], dict[str, Any] | None]:
    try:
        pid = int(lease["pid"])
    except (KeyError, TypeError, ValueError):
        return False, ["invalid_lease:missing_pid"], None
    try:
        snapshot = process_snapshot(pid)
    except psutil.ZombieProcess as exc:
        return False, [f"process_inspection_failed:{type(exc).__name__}"], None
    except psutil.NoSuchProcess:
        return False, ["process_absent:NoSuchProcess"], None
    except (psutil.Error, OSError) as exc:
        return False, [f"process_inspection_failed:{type(exc).__name__}"], None
    issues = lease_snapshot_issues(lease, snapshot, host=host, port=port)
    return not issues, issues, snapshot

def persist_receipt(lease_path: Path, lease: dict[str, Any], event: str, **details: Any) -> Path:
    path = receipt_path_for(lease_path, str(lease.get("lease_id", "unknown")), event)
    atomic_write_json(
        path,
        {
            "schema_version": LEASE_SCHEMA_VERSION,
            "event": event,
            "recorded_at": utc_now(),
            "lease_id": lease.get("lease_id"),
            "owner_task_id": lease.get("owner_task_id"),
            "pid": lease.get("pid"),
            "process_create_time": lease.get("process_create_time"),
            **details,
        },
    )
    return path


def shlex_quote(value: str) -> str:
    return "'" + value.replace("'", "'\"'\"'") + "'"


def is_wsl() -> bool:
    release = platform.release().lower()
    version = platform.version().lower()
    return "microsoft" in release or "microsoft" in version or bool(os.environ.get("WSL_INTEROP"))


def agent_url(host: str = DEFAULT_AGENT_HOST, port: int = DEFAULT_AGENT_PORT, path: str = "/v1/ready") -> str:
    return f"http://{host}:{port}{path}"


def probe_agent(host: str, port: int, *, timeout: float = 2.0) -> tuple[bool, dict[str, Any]]:
    try:
        with request.urlopen(agent_url(host, port), timeout=timeout) as response:  # noqa: S310 - loopback-only agent probe
            payload = json.loads(response.read().decode("utf-8"))
        ok = response.status == 200 and payload.get("status") == "ok" and payload.get("service") == "nullclaw-agent"
        return ok, payload
    except (OSError, error.URLError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return False, {"error": str(exc)}


def endpoint_listener_snapshot(host: str, port: int) -> dict[str, Any]:
    """Report every listening socket on the endpoint port without granting kill authority."""

    try:
        connections = psutil.net_connections(kind="tcp")
    except (psutil.Error, OSError) as exc:
        return {
            "ok": False,
            "bound": None,
            "listeners": [],
            "error": f"{type(exc).__name__}: {exc}",
            "host": host,
            "port": int(port),
        }
    listeners: list[dict[str, Any]] = []
    for connection in connections:
        if str(connection.status).upper() != str(psutil.CONN_LISTEN).upper():
            continue
        local_address = connection.laddr
        if not local_address:
            continue
        try:
            address = str(local_address.ip)
            local_port = int(local_address.port)
        except AttributeError:
            try:
                address = str(local_address[0])
                local_port = int(local_address[1])
            except (IndexError, TypeError, ValueError):
                continue
        if local_port != int(port):
            continue
        listeners.append(
            {
                "pid": connection.pid,
                "address": address,
                "port": local_port,
                "scope": (
                    "wildcard"
                    if address in {"0.0.0.0", "::", ""}
                    else "loopback"
                    if address in {"127.0.0.1", "::1"}
                    else "interface"
                ),
            }
        )
    listeners.sort(key=lambda item: (str(item["address"]), int(item["pid"] or -1)))
    return {
        "ok": True,
        "bound": bool(listeners),
        "listeners": listeners,
        "error": "",
        "host": host,
        "port": int(port),
    }

def tmux_has_session(session: str) -> bool:
    if not shutil.which("tmux"):
        return False
    result = subprocess.run(
        ["tmux", "has-session", "-t", tmux_exact_target(session)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return result.returncode == 0


def tmux_exact_target(session_or_id: str) -> str:
    if TMUX_SESSION_ID_PATTERN.fullmatch(session_or_id):
        return session_or_id
    return f"={session_or_id}"


def tmux_session_id(session: str) -> str:
    result = subprocess.run(
        [
            "tmux",
            "display-message",
            "-p",
            "-t",
            tmux_exact_target(session),
            "#{session_id}",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )
    session_id = result.stdout.strip()
    if result.returncode != 0 or not TMUX_SESSION_ID_PATTERN.fullmatch(session_id):
        raise RuntimeError(f"tmux session {session!r} has no immutable session id")
    return session_id


def tmux_session_for_endpoint(session: str, host: str, port: int) -> str:
    if session != DEFAULT_SESSION:
        return session
    if host == DEFAULT_AGENT_HOST and int(port) == int(DEFAULT_AGENT_PORT):
        return session
    host_token = "".join(ch if ch.isalnum() else "-" for ch in host).strip("-") or "host"
    return f"{session}-{host_token}-{int(port)}"


def tmux_session_matches_agent(session: str, port: int) -> bool:
    if not tmux_has_session(session):
        return False
    result = subprocess.run(
        ["tmux", "list-panes", "-t", tmux_exact_target(session), "-F", "#{pane_pid}"],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return False
    for pid in result.stdout.splitlines():
        pid = pid.strip()
        if not pid.isdigit():
            continue
        ps_result = subprocess.run(
            ["ps", "-o", "args=", "-p", pid],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            check=False,
        )
        if ps_result.returncode != 0:
            continue
        details = ps_result.stdout
        has_requested_port = f"--port {int(port)}" in details or f"--port={int(port)}" in details
        uses_default_port = "--port" not in details and int(port) == int(DEFAULT_AGENT_PORT)
        if "scripts/nullclaw_agent.py" in details and (has_requested_port or uses_default_port):
            return True
    return False


def kill_tmux_session(session_id: str) -> None:
    if not TMUX_SESSION_ID_PATTERN.fullmatch(session_id):
        raise RuntimeError("tmux cleanup requires an immutable session id, not a reusable name")
    subprocess.run(
        ["tmux", "kill-session", "-t", session_id],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )


def tmux_pane_pid(session: str) -> int:
    result = subprocess.run(
        ["tmux", "list-panes", "-t", tmux_exact_target(session), "-F", "#{pane_pid}"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )
    pids = sorted({int(value.strip()) for value in result.stdout.splitlines() if value.strip().isdigit()})
    if result.returncode != 0 or len(pids) != 1:
        raise RuntimeError(f"tmux session {session!r} does not expose one exact live pane PID")
    return pids[0]


def _verify_wsl_session_released(session: str, host: str, port: int) -> dict[str, Any]:
    deadline = time.monotonic() + DEFAULT_CLEANUP_WAIT_SECONDS
    while tmux_has_session(session) and time.monotonic() < deadline:
        time.sleep(0.1)
    listener = endpoint_listener_snapshot(host, port)
    session_released = not tmux_has_session(session)
    return {
        "ok": bool(session_released and listener["ok"] and not listener["bound"]),
        "session_released": session_released,
        "listener_bound": listener["bound"],
        "listeners": listener["listeners"],
        "listener_error": listener["error"],
    }


def start_wsl_tmux(
    host: str,
    port: int,
    session: str,
    log_path: Path,
    *,
    lease_path: Path | None = None,
    owner_id: str | None = None,
) -> dict[str, Any]:
    if not shutil.which("tmux"):
        raise RuntimeError("tmux is required for WSL detached agent startup")
    lease_path = lease_path or default_lease_path(host, port)
    spec = launch_spec(
        host,
        port,
        lease_path=lease_path,
        shelf_life_seconds=DEFAULT_CHILD_SHELF_LIFE_SECONDS,
    )

    if tmux_has_session(session):
        lease, lease_error = read_lease(lease_path)
        if lease_error or lease is None:
            raise RuntimeError(
                "existing tmux session has no valid exact-owner lease; refusing command/name-only cleanup"
            )
        immutable_session_id = tmux_session_id(session)
        if lease.get("tmux_session_id") != immutable_session_id:
            raise RuntimeError("existing tmux session id does not match its exact-owner lease")
        exact, issues, _snapshot = verify_lease_process(lease, host=host, port=port)
        pane_pid = tmux_pane_pid(immutable_session_id)
        if (
            not exact
            or int(lease.get("pid", -1)) != pane_pid
            or not tmux_session_matches_agent(immutable_session_id, port)
        ):
            raise RuntimeError(f"existing tmux session ownership mismatch: {issues}")
        previous_owner = lease.get("owner_task_id")
        resolved_owner = owner_task_id(owner_id)
        if previous_owner not in {None, "", resolved_owner}:
            raise RuntimeError("existing tmux lease belongs to a different owner; explicit terminal handoff required")
        ready, _payload = probe_agent(host, port)
        if ready:
            lease["owner_task_id"] = resolved_owner
            lease["owner_id"] = resolved_owner
            lease["state"] = "running"
            lease["adopted_at"] = utc_now()
            renew_lease_expiration(lease)
            atomic_write_json(lease_path, lease)
            persist_receipt(
                lease_path,
                lease,
                "lease-adopted",
                ok=True,
                state="adopted",
                previous_owner_task_id=previous_owner,
            )
            return lease
        kill_tmux_session(immutable_session_id)
        released = _verify_wsl_session_released(immutable_session_id, host, port)
        event = "cleaned" if released["ok"] else "cleanup-incomplete"
        persist_receipt(
            lease_path,
            lease,
            event,
            ok=released["ok"],
            state=event.replace("-", "_"),
            session_released=released["session_released"],
            listener_bound=released["listener_bound"],
            listeners=released["listeners"],
            listener_error=released["listener_error"],
        )
        if not released["ok"]:
            raise RuntimeError("existing exact tmux child cleanup could not prove reap and listener release")

    pending = build_pending_lease(
        host,
        port,
        lease_path=lease_path,
        owner_id=owner_id,
        spec=spec,
        start_mode="wsl_tmux",
    )
    pending["tmux_session_name"] = session
    atomic_write_json(lease_path, pending)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    command = (
        f"cd {shlex_quote(str(REPO_ROOT))} && "
        f"PYTHONPATH=. exec {shlex_quote(sys.executable)} scripts/nullclaw_agent.py "
        f"--host {shlex_quote(host)} --port {int(port)} "
        f"--max-lifetime-seconds {int(DEFAULT_CHILD_SHELF_LIFE_SECONDS)} "
        f"--lease-path {shlex_quote(str(lease_path))} "
        f">> {shlex_quote(str(log_path))} 2>&1"
    )
    immutable_session_id = ""
    try:
        subprocess.run(["tmux", "new-session", "-d", "-s", session, command], check=True)
        immutable_session_id = tmux_session_id(session)
        pane_pid = tmux_pane_pid(immutable_session_id)
        snapshot = process_snapshot(pane_pid)
        lease = {
            **pending,
            "tmux_session_id": immutable_session_id,
            "pid": pane_pid,
            "process_create_time": snapshot["create_time"],
            "executable_path": snapshot["executable_path"],
            "executable_sha256": snapshot["executable_sha256"],
            "process_command": snapshot["command"],
            "process_command_sha256": snapshot["command_sha256"],
            "repo_script_identity": {
                "repo_root": spec["repo_root"],
                "script_path": spec["script_path"],
                "script_sha256": spec["script_sha256"],
            },
            "state": "starting",
        }
        atomic_write_json(lease_path, lease)
        return lease
    except (OSError, RuntimeError, psutil.Error, subprocess.SubprocessError) as exc:
        # Never convert the reusable session name into destructive authority.
        # Cleanup is allowed only after the immutable id was captured.
        if immutable_session_id:
            if tmux_has_session(immutable_session_id):
                kill_tmux_session(immutable_session_id)
            observed = _verify_wsl_session_released(immutable_session_id, host, port)
            cleanup = {
                **observed,
                "ok": bool(observed["ok"] and not tmux_has_session(immutable_session_id)),
                "immutable_session_id_available": True,
            }
        else:
            # Name-only absence is observation, not proof that the exact launch
            # session was reaped. Keep the terminal state cleanup-incomplete.
            observed = _verify_wsl_session_released(session, host, port)
            cleanup = {
                **observed,
                "ok": False,
                "immutable_session_id_available": False,
                "cleanup_proof": "missing_immutable_session_id",
            }
        pending["state"] = "launch_failed_reaped" if cleanup["ok"] else "launch_failed_cleanup_incomplete"
        pending["error"] = f"{type(exc).__name__}: {exc}"
        pending["cleanup"] = cleanup
        try:
            atomic_write_json(lease_path, pending)
            persist_receipt(
                lease_path,
                pending,
                "launch-failed",
                ok=False,
                state=pending["state"],
                cleanup=cleanup,
                error=pending["error"],
            )
        except OSError:
            pass
        raise RuntimeError(
            f"WSL/tmux launch failed; exact cleanup state={pending['state']}: {exc}"
        ) from exc


def start_detached_python(
    host: str,
    port: int,
    log_path: Path,
    *,
    lease_path: Path | None = None,
    owner_id: str | None = None,
) -> dict[str, Any]:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    lease_path = lease_path or default_lease_path(host, port)
    spec = launch_spec(
        host,
        port,
        lease_path=lease_path,
        shelf_life_seconds=DEFAULT_CHILD_SHELF_LIFE_SECONDS,
    )
    pending = build_pending_lease(
        host,
        port,
        lease_path=lease_path,
        owner_id=owner_id,
        spec=spec,
        start_mode="detached_python",
    )
    # A durable pre-spawn marker ensures a crash cannot silently turn an
    # uncertain launch into authority to start another child.
    atomic_write_json(lease_path, pending)

    stdout = log_path.open("a", encoding="utf-8")
    try:
        kwargs = windows_no_window_subprocess_kwargs(
            {
                "cwd": str(REPO_ROOT),
                "stdout": stdout,
                "stderr": subprocess.STDOUT,
                "stdin": subprocess.DEVNULL,
                "start_new_session": os.name != "nt",
            }
        )
        try:
            process = subprocess.Popen(  # noqa: S603 - starts repo-local loopback agent only
                spec["command"],
                **kwargs,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            pending["state"] = "launch_failed"
            pending["error"] = f"{type(exc).__name__}: {exc}"
            try:
                persist_receipt(
                    lease_path,
                    pending,
                    "launch-failed",
                    ok=False,
                    state="launch_failed",
                    error=pending["error"],
                )
                lease_path.unlink(missing_ok=True)
            except OSError:
                try:
                    atomic_write_json(lease_path, pending)
                except OSError:
                    pass
            raise
    finally:
        stdout.close()

    try:
        snapshot = process_snapshot(process.pid)
    except (psutil.Error, OSError) as exc:
        process.terminate()
        try:
            process.wait(timeout=DEFAULT_CLEANUP_WAIT_SECONDS)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=DEFAULT_CLEANUP_WAIT_SECONDS)
        pending.update(
            {
                "pid": process.pid,
                "state": "identity_capture_failed_reaped",
                "error": f"{type(exc).__name__}: {exc}",
            }
        )
        try:
            atomic_write_json(lease_path, pending)
        except OSError:
            pass
        raise RuntimeError(f"could not capture detached child identity: {exc}") from exc

    lease = {
        **pending,
        "pid": process.pid,
        "process_create_time": snapshot["create_time"],
        "executable_path": snapshot["executable_path"],
        "executable_sha256": spec["executable_sha256"],
        "process_command": snapshot["command"],
        "process_command_sha256": snapshot["command_sha256"],
        "repo_script_identity": {
            "repo_root": spec["repo_root"],
            "script_path": spec["script_path"],
            "script_sha256": spec["script_sha256"],
        },
        "job_object_name": None,
        "state": "starting",
    }
    if job_ownership_supported():
        # Native Windows: place the child under a private Job Object so
        # cleanup can terminate the whole tree atomically (#31). Every
        # descendant spawned after this assignment is captured by the job.
        # Failure here fails closed: the child is reaped, never left
        # running without job ownership.
        try:
            job_object_name = job_name_for_lease(str(pending["lease_id"]))
            owned_job = create_job_for_pid(process.pid, job_object_name)
            owned_job.close()
        except (JobObjectError, OSError, ValueError) as exc:
            process.terminate()
            try:
                process.wait(timeout=DEFAULT_CLEANUP_WAIT_SECONDS)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=DEFAULT_CLEANUP_WAIT_SECONDS)
            pending.update(
                {
                    "pid": process.pid,
                    "state": "job_assignment_failed_reaped",
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
            try:
                atomic_write_json(lease_path, pending)
            except OSError:
                pass
            raise RuntimeError(f"could not assign detached child to its job object: {exc}") from exc
        lease["job_object_name"] = job_object_name
        lease["descendant_ownership"] = f"windows_job_object:{job_object_name}"
    try:
        atomic_write_json(lease_path, lease)
    except OSError as exc:
        cleanup: dict[str, Any] = {"ok": False, "state": "cleanup_not_run"}
        cleanup_error = ""
        try:
            cleanup = terminate_owned_process_tree(
                lease,
                lease_path=lease_path,
                host=host,
                port=port,
            )
        except Exception as cleanup_exc:  # cleanup must still reap the direct handle
            cleanup_error = f"{type(cleanup_exc).__name__}: {cleanup_exc}"
        try:
            process.wait(timeout=DEFAULT_CLEANUP_WAIT_SECONDS)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=DEFAULT_CLEANUP_WAIT_SECONDS)
        pending.update(
            {
                "pid": process.pid,
                "process_create_time": snapshot["create_time"],
                "state": "lease_finalize_failed_reaped" if cleanup.get("ok") else "lease_finalize_failed_cleanup_incomplete",
                "error": f"{type(exc).__name__}: {exc}",
                "cleanup": cleanup,
                "cleanup_error": cleanup_error,
            }
        )
        try:
            atomic_write_json(lease_path, pending)
        except OSError:
            pass
        raise RuntimeError(
            f"lease persistence failed after spawn; exact child cleanup state={cleanup.get('state')}: {exc}"
        ) from exc
    return lease

def _terminate_job_for_absent_root(
    lease: dict[str, Any],
    *,
    lease_path: Path,
    host: str,
    port: int,
    wait_seconds: float,
) -> dict[str, Any] | None:
    """Terminate the lease's recorded job when the root process is already gone.

    The root can exit while job-owned descendants stay alive; accepting root
    absence as terminal without reaping the job leaves exactly the orphaned
    helper tree the Job Object is meant to own. Returns None when there is
    no job to terminate (non-Windows host, pre-job lease, or a job name
    that re-derives cleanly but no longer exists), so the caller keeps the
    existing already_exited logic.
    """
    job_name, identity_issue = _recorded_job_name(lease)
    if identity_issue is not None:
        # Ambiguous ownership over a possibly-live job: never claim
        # already_exited; the receipt keeps the mismatch deterministic.
        return _finalize_cleanup_result(
            lease,
            lease_path=lease_path,
            host=host,
            port=port,
            terminated_pids=[],
            remaining_owned_processes=[],
            issues=[identity_issue],
        )
    if job_name is None:
        return None
    try:
        with open_job(job_name) as job:
            termination = job.terminate(wait_seconds=wait_seconds)
    except (JobObjectError, OSError):
        # The job no longer exists (or cannot be opened): nothing to reap.
        return None
    issues = list(termination["issues"])
    remaining_owned_processes = [
        {"pid": int(remaining_pid), "create_time": None}
        for remaining_pid in termination["remaining_pids"]
    ]
    return _finalize_cleanup_result(
        lease,
        lease_path=lease_path,
        host=host,
        port=port,
        terminated_pids=termination["terminated_pids"],
        remaining_owned_processes=remaining_owned_processes,
        issues=issues,
    )


def terminate_owned_process_tree(
    lease: dict[str, Any],
    *,
    lease_path: Path,
    host: str,
    port: int,
    wait_seconds: float = DEFAULT_CLEANUP_WAIT_SECONDS,
) -> dict[str, Any]:
    matches, issues, snapshot = verify_lease_process(lease, host=host, port=port)
    if not matches:
        if snapshot is None and "process_absent:NoSuchProcess" in issues:
            # The root is gone, but a recorded job may still own live
            # descendants. Re-derive and terminate it before accepting
            # root absence as terminal.
            job_result = _terminate_job_for_absent_root(
                lease,
                lease_path=lease_path,
                host=host,
                port=port,
                wait_seconds=wait_seconds,
            )
            if job_result is not None:
                return job_result
            listener = endpoint_listener_snapshot(host, port)
            ok = bool(listener["ok"] and not listener["bound"])
            state = "already_exited" if ok else "cleanup_incomplete"
            receipt = persist_receipt(
                lease_path,
                lease,
                state,
                ok=ok,
                state=state,
                issues=issues,
                remaining_owned_processes=[],
                listener_bound=listener["bound"],
                listeners=listener["listeners"],
                listener_error=listener["error"],
            )
            lease["state"] = state
            lease["terminal_timestamp"] = utc_now()
            lease["cleanup_receipt_path"] = str(receipt)
            atomic_write_json(lease_path, lease)
            return {
                "ok": ok,
                "state": state,
                "remaining_owned_processes": [],
                "listener_bound": listener["bound"],
                "listeners": listener["listeners"],
                "receipt_path": str(receipt),
            }
        if snapshot is None:
            receipt = persist_receipt(
                lease_path,
                lease,
                "cleanup-incomplete",
                ok=False,
                state="cleanup_incomplete",
                issues=issues,
                remaining_owned_processes=[],
                listener_bound=None,
            )
            return {
                "ok": False,
                "state": "cleanup_incomplete",
                "issues": issues,
                "remaining_owned_processes": [],
                "listener_bound": None,
                "receipt_path": str(receipt),
            }
        receipt = persist_receipt(
            lease_path,
            lease,
            "ownership-mismatch",
            ok=False,
            state="ownership_mismatch",
            issues=issues,
            observed_process=snapshot,
        )
        return {
            "ok": False,
            "state": "ownership_mismatch",
            "issues": issues,
            "receipt_path": str(receipt),
        }

    try:
        root = psutil.Process(int(lease["pid"]))
        reopened_snapshot = process_snapshot_from_process(root)
    except psutil.ZombieProcess as exc:
        receipt = persist_receipt(
            lease_path,
            lease,
            "cleanup-incomplete",
            ok=False,
            state="cleanup_incomplete",
            issues=[f"root_revalidation_failed:{type(exc).__name__}"],
            remaining_owned_processes=[],
            listener_bound=None,
        )
        return {
            "ok": False,
            "state": "cleanup_incomplete",
            "remaining_owned_processes": [],
            "listener_bound": None,
            "receipt_path": str(receipt),
        }
    except psutil.NoSuchProcess:
        # The root verified but disappeared before tree capture: same
        # orphan risk as the verify-absent branch — reap the recorded job
        # before accepting root absence as terminal.
        job_result = _terminate_job_for_absent_root(
            lease,
            lease_path=lease_path,
            host=host,
            port=port,
            wait_seconds=wait_seconds,
        )
        if job_result is not None:
            return job_result
        listener = endpoint_listener_snapshot(host, port)
        ok = bool(listener["ok"] and not listener["bound"])
        state = "already_exited" if ok else "cleanup_incomplete"
        receipt = persist_receipt(
            lease_path,
            lease,
            state,
            ok=ok,
            state=state,
            issues=["process_disappeared_before_tree_capture"],
            remaining_owned_processes=[],
            listener_bound=listener["bound"],
            listeners=listener["listeners"],
            listener_error=listener["error"],
        )
        return {
            "ok": ok,
            "state": state,
            "remaining_owned_processes": [],
            "listener_bound": listener["bound"],
            "listeners": listener["listeners"],
            "receipt_path": str(receipt),
        }
    except (psutil.Error, OSError) as exc:
        receipt = persist_receipt(
            lease_path,
            lease,
            "cleanup-incomplete",
            ok=False,
            state="cleanup_incomplete",
            issues=[f"root_revalidation_failed:{type(exc).__name__}"],
            remaining_owned_processes=[],
            listener_bound=None,
        )
        return {
            "ok": False,
            "state": "cleanup_incomplete",
            "remaining_owned_processes": [],
            "listener_bound": None,
            "receipt_path": str(receipt),
        }

    reopened_issues = lease_snapshot_issues(lease, reopened_snapshot, host=host, port=port)
    if reopened_issues:
        receipt = persist_receipt(
            lease_path,
            lease,
            "ownership-mismatch",
            ok=False,
            state="ownership_mismatch",
            issues=["root_revalidation_mismatch", *reopened_issues],
            observed_process=reopened_snapshot,
        )
        return {
            "ok": False,
            "state": "ownership_mismatch",
            "issues": ["root_revalidation_mismatch", *reopened_issues],
            "receipt_path": str(receipt),
        }

    job_result = _terminate_owned_job(
        lease,
        root,
        lease_path=lease_path,
        host=host,
        port=port,
        wait_seconds=wait_seconds,
    )
    if job_result is not None:
        return job_result

    return _terminate_owned_tree_legacy(
        lease,
        root,
        lease_path=lease_path,
        host=host,
        port=port,
        wait_seconds=wait_seconds,
    )


def _recorded_job_name(lease: dict[str, Any]) -> tuple[str | None, str | None]:
    """Return (job_name, mismatch_issue) for the lease's recorded job.

    `mismatch_issue` is `"job_identity_mismatch"` when the lease names a job
    that cannot be re-derived from its lease id — ambiguous ownership that
    must never produce a clean terminal receipt. Otherwise None.
    """
    if not job_ownership_supported():
        return None, None
    job_name = lease.get("job_object_name")
    if not isinstance(job_name, str) or not job_name:
        return None, None
    try:
        expected_name = job_name_for_lease(str(lease.get("lease_id", "")))
    except ValueError:
        expected_name = ""
    if job_name != expected_name:
        return None, "job_identity_mismatch"
    return job_name, None


def _terminate_owned_job(
    lease: dict[str, Any],
    root: Any,
    *,
    lease_path: Path,
    host: str,
    port: int,
    wait_seconds: float,
) -> dict[str, Any] | None:
    """Terminate the lease's Windows Job Object atomically, when applicable.

    Returns None when the job path does not apply (non-Windows host, or a
    lease that predates job ownership), so the caller falls back to the
    legacy psutil descendant sweep. Job-path ambiguity (unopenable job,
    name mismatch, membership mismatch) also falls back to the legacy
    sweep with the reason recorded in the receipt issues: a best-effort
    reaped tree beats a refused cleanup, and the receipt keeps the
    failure deterministic.
    """
    job_name, identity_issue = _recorded_job_name(lease)
    if identity_issue is not None:
        # Ambiguous job identity: never touch a job we cannot re-derive
        # from this lease, and never let the fallback report a clean
        # receipt over ambiguous ownership.
        return _terminate_owned_tree_legacy(
            lease,
            root,
            lease_path=lease_path,
            host=host,
            port=port,
            wait_seconds=wait_seconds,
            extra_issues=(identity_issue,),
        )
    if job_name is None:
        return None
    pid = int(lease["pid"])
    try:
        with open_job(job_name) as job:
            if not job.contains_pid(pid):
                return _terminate_owned_tree_legacy(
                    lease,
                    root,
                    lease_path=lease_path,
                    host=host,
                    port=port,
                    wait_seconds=wait_seconds,
                    extra_issues=["job_membership_mismatch"],
                )
            termination = job.terminate(wait_seconds=wait_seconds)
    except (JobObjectError, OSError) as exc:
        return _terminate_owned_tree_legacy(
            lease,
            root,
            lease_path=lease_path,
            host=host,
            port=port,
            wait_seconds=wait_seconds,
            extra_issues=[f"job_terminate_failed:{type(exc).__name__}"],
        )
    issues = list(termination["issues"])
    remaining_owned_processes = [
        {"pid": int(remaining_pid), "create_time": None}
        for remaining_pid in termination["remaining_pids"]
    ]
    return _finalize_cleanup_result(
        lease,
        lease_path=lease_path,
        host=host,
        port=port,
        terminated_pids=[int(terminated_pid) for terminated_pid in termination["terminated_pids"]],
        remaining_owned_processes=remaining_owned_processes,
        issues=issues,
    )


def _finalize_cleanup_result(
    lease: dict[str, Any],
    *,
    lease_path: Path,
    host: str,
    port: int,
    terminated_pids: list[int],
    remaining_owned_processes: list[dict[str, Any]],
    issues: list[str],
) -> dict[str, Any]:
    """Shared cleanup tail: listener verification, receipt, lease update."""
    listener = endpoint_listener_snapshot(host, port)
    ok = bool(
        not remaining_owned_processes
        and not issues
        and listener["ok"]
        and not listener["bound"]
    )
    state = "cleaned" if ok else "cleanup_incomplete"
    receipt = persist_receipt(
        lease_path,
        lease,
        state,
        ok=ok,
        state=state,
        terminated_pids=sorted({int(terminated_pid) for terminated_pid in terminated_pids}),
        remaining_owned_processes=remaining_owned_processes,
        issues=issues,
        listener_bound=listener["bound"],
        listeners=listener["listeners"],
        listener_error=listener["error"],
    )
    lease["state"] = state
    lease["terminal_timestamp"] = utc_now()
    lease["cleanup_receipt_path"] = str(receipt)
    atomic_write_json(lease_path, lease)
    return {
        "ok": ok,
        "state": state,
        "remaining_owned_processes": remaining_owned_processes,
        "issues": issues,
        "listener_bound": listener["bound"],
        "listeners": listener["listeners"],
        "listener_error": listener["error"],
        "receipt_path": str(receipt),
    }


def _terminate_owned_tree_legacy(
    lease: dict[str, Any],
    root: Any,
    *,
    lease_path: Path,
    host: str,
    port: int,
    wait_seconds: float,
    extra_issues: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Legacy psutil descendant sweep.

    Kept for non-Windows hosts, pre-job leases, and as the best-effort
    fallback when the job path is ambiguous. `extra_issues` carries the
    job-path fallback reason into the receipt.
    """
    try:
        owned = list(reversed(root.children(recursive=True)))
    except psutil.ZombieProcess as exc:
        receipt = persist_receipt(
            lease_path,
            lease,
            "cleanup-incomplete",
            ok=False,
            state="cleanup_incomplete",
            issues=[*extra_issues, f"tree_capture_failed:{type(exc).__name__}"],
            remaining_owned_processes=[],
            listener_bound=None,
        )
        return {
            "ok": False,
            "state": "cleanup_incomplete",
            "issues": [*extra_issues, f"tree_capture_failed:{type(exc).__name__}"],
            "remaining_owned_processes": [],
            "listener_bound": None,
            "receipt_path": str(receipt),
        }
    except psutil.NoSuchProcess:
        owned = []
    except psutil.Error as exc:
        receipt = persist_receipt(
            lease_path,
            lease,
            "cleanup-incomplete",
            ok=False,
            state="cleanup_incomplete",
            issues=[*extra_issues, f"tree_capture_failed:{type(exc).__name__}"],
            remaining_owned_processes=[],
            listener_bound=None,
        )
        return {
            "ok": False,
            "state": "cleanup_incomplete",
            "issues": [*extra_issues, f"tree_capture_failed:{type(exc).__name__}"],
            "remaining_owned_processes": [],
            "listener_bound": None,
            "receipt_path": str(receipt),
        }

    identities: list[tuple[psutil.Process, float]] = []
    identity_issues: list[str] = []
    for process in [*owned, root]:
        try:
            identities.append((process, process.create_time()))
        except psutil.ZombieProcess as exc:
            identity_issues.append(f"identity_capture_failed:{process.pid}:{type(exc).__name__}")
        except psutil.NoSuchProcess:
            continue
        except psutil.Error as exc:
            identity_issues.append(f"identity_capture_failed:{process.pid}:{type(exc).__name__}")
    if identity_issues:
        receipt = persist_receipt(
            lease_path,
            lease,
            "cleanup-incomplete",
            ok=False,
            state="cleanup_incomplete",
            issues=[*extra_issues, *identity_issues],
            remaining_owned_processes=[],
            listener_bound=None,
        )
        return {
            "ok": False,
            "state": "cleanup_incomplete",
            "issues": [*extra_issues, *identity_issues],
            "remaining_owned_processes": [],
            "listener_bound": None,
            "receipt_path": str(receipt),
        }

    signal_issues: list[str] = []
    stable_handles: list[Any] = []
    for process, create_time in identities:
        try:
            stable_handles.append(open_stable_process_signal(process.pid, create_time))
        except ProcessLookupError:
            continue
        except (OSError, RuntimeError, psutil.Error) as exc:
            signal_issues.append(f"stable_handle_failed:{process.pid}:{type(exc).__name__}:{exc}")
    # Never partially signal a tree. If any live identity could not be pinned to
    # an OS handle/pidfd, close every acquired handle and fail closed.
    if signal_issues:
        for handle in stable_handles:
            handle.close()
        receipt = persist_receipt(
            lease_path,
            lease,
            "cleanup-incomplete",
            ok=False,
            state="cleanup_incomplete",
            issues=[*extra_issues, *signal_issues],
            remaining_owned_processes=[
                {"pid": process.pid, "create_time": created}
                for process, created in identities
            ],
            listener_bound=None,
        )
        return {
            "ok": False,
            "state": "cleanup_incomplete",
            "issues": [*extra_issues, *signal_issues],
            "remaining_owned_processes": [
                {"pid": process.pid, "create_time": created}
                for process, created in identities
            ],
            "listener_bound": None,
            "receipt_path": str(receipt),
        }

    try:
        for handle in stable_handles:
            try:
                handle.terminate()
            except (OSError, RuntimeError) as exc:
                signal_issues.append(f"terminate_failed:{handle.pid}:{type(exc).__name__}:{exc}")

        deadline = time.monotonic() + max(0.1, wait_seconds)
        alive: list[Any] = []
        for handle in stable_handles:
            try:
                if not handle.wait(max(0.0, deadline - time.monotonic())):
                    alive.append(handle)
            except (OSError, RuntimeError) as exc:
                alive.append(handle)
                signal_issues.append(f"wait_failed:{handle.pid}:{type(exc).__name__}:{exc}")

        for handle in alive:
            try:
                handle.kill()
            except (OSError, RuntimeError) as exc:
                signal_issues.append(f"kill_failed:{handle.pid}:{type(exc).__name__}:{exc}")

        kill_deadline = time.monotonic() + max(0.1, wait_seconds)
        remaining: list[dict[str, Any]] = []
        for handle in alive:
            try:
                if not handle.wait(max(0.0, kill_deadline - time.monotonic())):
                    remaining.append(
                        {"pid": handle.pid, "create_time": handle.expected_create_time}
                    )
            except (OSError, RuntimeError) as exc:
                remaining.append(
                    {"pid": handle.pid, "create_time": handle.expected_create_time}
                )
                signal_issues.append(
                    f"kill_wait_failed:{handle.pid}:{type(exc).__name__}:{exc}"
                )
    finally:
        for handle in stable_handles:
            handle.close()

    return _finalize_cleanup_result(
        lease,
        lease_path=lease_path,
        host=host,
        port=port,
        terminated_pids=[handle.pid for handle in stable_handles],
        remaining_owned_processes=remaining,
        issues=[*extra_issues, *signal_issues],
    )

def reconcile_detached_lease(
    *,
    lease_path: Path,
    host: str,
    port: int,
    owner_id: str,
) -> dict[str, Any]:
    lease, error_message = read_lease(lease_path)
    if error_message:
        return {"state": "lease_invalid", "ok": False, "error": error_message}
    if lease is None:
        return {"state": "absent", "ok": True}
    matches, issues, snapshot = verify_lease_process(lease, host=host, port=port)
    if matches:
        previous_owner = lease.get("owner_task_id")
        prior_owners = [str(value) for value in lease.get("previous_owner_task_ids", []) if value]
        if previous_owner and previous_owner != owner_id and str(previous_owner) not in prior_owners:
            prior_owners.append(str(previous_owner))
        if previous_owner not in {None, "", owner_id}:
            return {
                "state": "owner_handoff_required",
                "ok": False,
                "lease": lease,
                "issues": ["owner_mismatch_without_explicit_terminal_handoff"],
            }
        lease["previous_owner_task_ids"] = prior_owners
        lease["owner_task_id"] = owner_id
        lease["owner_id"] = owner_id
        lease["adopted_at"] = utc_now()
        renew_lease_expiration(lease)
        lease["state"] = "starting"
        atomic_write_json(lease_path, lease)
        receipt = persist_receipt(
            lease_path,
            lease,
            "lease-adopted",
            ok=True,
            state="adopted",
            previous_owner_task_id=previous_owner,
            observed_process=snapshot,
        )
        return {"state": "adopted", "ok": True, "lease": lease, "receipt_path": str(receipt)}
    if snapshot is None and "process_absent:NoSuchProcess" in issues:
        lease["state"] = "exited"
        lease["terminal_timestamp"] = utc_now()
        atomic_write_json(lease_path, lease)
        receipt = persist_receipt(
            lease_path,
            lease,
            "process-exited",
            ok=True,
            state="exited",
            issues=issues,
        )
        return {"state": "exited", "ok": True, "lease": lease, "receipt_path": str(receipt)}
    if snapshot is None:
        receipt = persist_receipt(
            lease_path,
            lease,
            "inspection-failed",
            ok=False,
            state="inspection_failed",
            issues=issues,
        )
        return {
            "state": "inspection_failed",
            "ok": False,
            "lease": lease,
            "issues": issues,
            "receipt_path": str(receipt),
        }
    receipt = persist_receipt(
        lease_path,
        lease,
        "ownership-mismatch",
        ok=False,
        state="ownership_mismatch",
        issues=issues,
        observed_process=snapshot,
    )
    return {
        "state": "ownership_mismatch",
        "ok": False,
        "lease": lease,
        "issues": issues,
        "receipt_path": str(receipt),
    }

def choose_start_mode() -> str:
    if is_wsl() and shutil.which("tmux"):
        return "wsl_tmux"
    return "detached_python"


def finalize_native_readiness(
    lease: dict[str, Any],
    *,
    lease_path: Path,
    payload: dict[str, Any],
    reconciled: bool,
) -> str:
    lease["state"] = "running"
    lease["ready_timestamp"] = utc_now()
    renew_lease_expiration(lease)
    atomic_write_json(lease_path, lease)
    receipt = persist_receipt(
        lease_path,
        lease,
        "ready",
        ok=True,
        state="running",
        reconciled=reconciled,
        payload=payload,
    )
    return str(receipt)


def finalize_readiness_or_cleanup(
    lease: dict[str, Any],
    *,
    lease_path: Path,
    host: str,
    port: int,
    payload: dict[str, Any],
    reconciled: bool,
) -> dict[str, Any]:
    try:
        receipt_path = finalize_native_readiness(
            lease,
            lease_path=lease_path,
            payload=payload,
            reconciled=reconciled,
        )
        return {"ok": True, "state": "running", "receipt_path": receipt_path}
    except (OSError, TypeError, ValueError) as exc:
        cleanup: dict[str, Any] = {"ok": False, "state": "cleanup_not_run"}
        cleanup_error = ""
        try:
            cleanup = terminate_owned_process_tree(
                lease,
                lease_path=lease_path,
                host=host,
                port=port,
            )
        except Exception as cleanup_exc:
            cleanup_error = f"{type(cleanup_exc).__name__}: {cleanup_exc}"
        state = (
            "readiness_finalize_error_cleaned"
            if cleanup.get("ok")
            else "readiness_finalize_error_cleanup_incomplete"
        )
        try:
            persist_receipt(
                lease_path,
                lease,
                "readiness-finalize-failed",
                ok=False,
                state=state,
                error=f"{type(exc).__name__}: {exc}",
                cleanup=cleanup,
                cleanup_error=cleanup_error,
            )
        except OSError:
            pass
        return {
            "ok": False,
            "state": state,
            "error": f"{type(exc).__name__}: {exc}",
            "cleanup": cleanup,
            "cleanup_error": cleanup_error,
        }


def ensure_agent(
    *,
    host: str = DEFAULT_AGENT_HOST,
    port: int = DEFAULT_AGENT_PORT,
    session: str = DEFAULT_SESSION,
    log_path: Path | None = None,
    lease_path: Path | None = None,
    owner_id: str | None = None,
    start: bool = True,
    wait_seconds: float = 5.0,
) -> dict[str, Any]:
    log_path = log_path or REPO_ROOT / "logs" / f"nullclaw-agent-{port}.log"
    lease_path = lease_path or default_lease_path(host, port)
    resolved_owner_id = owner_task_id(owner_id)
    ok, payload = probe_agent(host, port)
    if ok:
        lease, lease_error = read_lease(lease_path)
        if lease_error:
            return {
                "ok": False,
                "state": "running_unverified",
                "ownership_state": "lease_invalid",
                "url": agent_url(host, port),
                "payload": payload,
                "lease_path": str(lease_path),
                "error": lease_error,
            }
        if lease is None:
            return {
                "ok": True,
                "state": "running",
                "ownership_state": "unowned",
                "url": agent_url(host, port),
                "payload": payload,
                "lease_path": "",
                "reconciled": False,
            }
        reconciliation = reconcile_detached_lease(
            lease_path=lease_path,
            host=host,
            port=port,
            owner_id=resolved_owner_id,
        )
        if reconciliation["ok"] and reconciliation["state"] == "adopted":
            native_lease = reconciliation["lease"]
            native_lease["state"] = "running"
            native_lease["lease_renewed_at"] = utc_now()
            atomic_write_json(lease_path, native_lease)
            return {
                "ok": True,
                "state": "running",
                "ownership_state": "exact_lease",
                "url": agent_url(host, port),
                "payload": payload,
                "lease_path": str(lease_path),
                "lease_id": native_lease.get("lease_id", ""),
                "reconciled": True,
                "receipt_path": reconciliation.get("receipt_path", ""),
            }
        if reconciliation["ok"] and reconciliation["state"] in {"absent", "exited"}:
            return {
                "ok": True,
                "state": "running",
                "ownership_state": "unowned",
                "url": agent_url(host, port),
                "payload": payload,
                "lease_path": str(lease_path),
                "reconciled": False,
                "lease_state": reconciliation["state"],
            }
        return {
            "ok": False,
            "state": "running_unverified",
            "ownership_state": reconciliation["state"],
            "url": agent_url(host, port),
            "payload": payload,
            "lease_path": str(lease_path),
            "issues": reconciliation.get("issues", []),
            "error": reconciliation.get("error", "healthy endpoint ownership could not be verified"),
            "receipt_path": reconciliation.get("receipt_path", ""),
        }
    if not start:
        return {"ok": False, "state": "stopped", "url": agent_url(host, port), "payload": payload}

    mode = choose_start_mode()
    if mode == "wsl_tmux":
        session = tmux_session_for_endpoint(session, host, port)
    native_lease: dict[str, Any] | None = None
    reconciled = False
    start_claim: dict[str, Any] | None = None
    try:
        if mode == "wsl_tmux":
            # Serialize the WSL path across reconciliation, lease writes, and
            # tmux launch just as the native path is serialized.  Without an
            # endpoint-scoped claim, concurrent callers can overwrite each
            # other's lease with different child identities.
            start_claim = acquire_start_claim(lease_path, resolved_owner_id)
            if not start_claim["ok"]:
                return {
                    "ok": False,
                    "state": start_claim["state"],
                    "mode": mode,
                    "url": agent_url(host, port),
                    "session": session,
                    "log_path": str(log_path),
                    "lease_path": str(lease_path),
                    "payload": payload,
                    "error": start_claim.get("error", "another exact startup claimant is active"),
                    "claim_path": start_claim.get("claim_path", ""),
                }
            try:
                wsl_lease = start_wsl_tmux(
                    host,
                    port,
                    session,
                    log_path,
                    lease_path=lease_path,
                    owner_id=resolved_owner_id,
                )
            finally:
                release_start_claim(start_claim)
            native_lease = wsl_lease if isinstance(wsl_lease, dict) else None
        else:
            start_claim = acquire_start_claim(lease_path, resolved_owner_id)
            if not start_claim["ok"]:
                return {
                    "ok": False,
                    "state": start_claim["state"],
                    "mode": mode,
                    "url": agent_url(host, port),
                    "log_path": str(log_path),
                    "lease_path": str(lease_path),
                    "payload": payload,
                    "error": start_claim.get("error", "another exact native startup claimant is active"),
                    "claim_path": start_claim.get("claim_path", ""),
                }
            try:
                reconciliation = reconcile_detached_lease(
                    lease_path=lease_path,
                    host=host,
                    port=port,
                    owner_id=resolved_owner_id,
                )
                if not reconciliation["ok"]:
                    return {
                        "ok": False,
                        "state": reconciliation["state"],
                        "mode": mode,
                        "url": agent_url(host, port),
                        "log_path": str(log_path),
                        "lease_path": str(lease_path),
                        "payload": payload,
                        "issues": reconciliation.get("issues", []),
                        "error": reconciliation.get("error", "existing lease could not be safely reconciled"),
                        "receipt_path": reconciliation.get("receipt_path", ""),
                    }
                if reconciliation["state"] == "adopted":
                    native_lease = reconciliation["lease"]
                    reconciled = True
                else:
                    launched_lease = start_detached_python(
                        host,
                        port,
                        log_path,
                        lease_path=lease_path,
                        owner_id=resolved_owner_id,
                    )
                    native_lease = launched_lease if isinstance(launched_lease, dict) else None
            finally:
                release_start_claim(start_claim)
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        return {
            "ok": False,
            "state": "start_error",
            "mode": mode,
            "url": agent_url(host, port),
            "session": session if mode == "wsl_tmux" else "",
            "log_path": str(log_path),
            "lease_path": str(lease_path),
            "payload": payload,
            "error": str(exc),
        }

    deadline = time.monotonic() + max(0.1, wait_seconds)
    last_payload: dict[str, Any] = payload
    while time.monotonic() < deadline:
        time.sleep(0.2)
        ok, last_payload = probe_agent(host, port)
        if ok:
            ready_receipt_path = ""
            if native_lease:
                finalized = finalize_readiness_or_cleanup(
                    native_lease,
                    lease_path=lease_path,
                    host=host,
                    port=port,
                    payload=last_payload,
                    reconciled=reconciled,
                )
                if not finalized["ok"]:
                    return {
                        "ok": False,
                        "state": finalized["state"],
                        "mode": mode,
                        "url": agent_url(host, port),
                        "session": session if mode == "wsl_tmux" else "",
                        "log_path": str(log_path),
                        "lease_path": str(lease_path),
                        "lease_id": native_lease.get("lease_id", ""),
                        "payload": last_payload,
                        "cleanup": finalized.get("cleanup"),
                        "error": finalized.get("error", ""),
                        "cleanup_error": finalized.get("cleanup_error", ""),
                    }
                ready_receipt_path = str(finalized["receipt_path"])
            return {
                "ok": True,
                "state": "started",
                "mode": mode,
                "url": agent_url(host, port),
                "session": session if mode == "wsl_tmux" else "",
                "log_path": str(log_path),
                "lease_path": str(lease_path) if native_lease else "",
                "lease_id": native_lease.get("lease_id", "") if native_lease else "",
                "reconciled": reconciled,
                "ready_receipt_path": ready_receipt_path,
                "payload": last_payload,
            }
    ok, last_payload = probe_agent(host, port)
    if ok:
        ready_receipt_path = ""
        if native_lease:
            finalized = finalize_readiness_or_cleanup(
                native_lease,
                lease_path=lease_path,
                host=host,
                port=port,
                payload=last_payload,
                reconciled=reconciled,
            )
            if not finalized["ok"]:
                return {
                    "ok": False,
                    "state": finalized["state"],
                    "mode": mode,
                    "url": agent_url(host, port),
                    "session": session if mode == "wsl_tmux" else "",
                    "log_path": str(log_path),
                    "lease_path": str(lease_path),
                    "lease_id": native_lease.get("lease_id", ""),
                    "payload": last_payload,
                    "cleanup": finalized.get("cleanup"),
                    "error": finalized.get("error", ""),
                    "cleanup_error": finalized.get("cleanup_error", ""),
                }
            ready_receipt_path = str(finalized["receipt_path"])
        return {
            "ok": True,
            "state": "started",
            "mode": mode,
            "url": agent_url(host, port),
            "session": session if mode == "wsl_tmux" else "",
            "log_path": str(log_path),
            "lease_path": str(lease_path) if native_lease else "",
            "lease_id": native_lease.get("lease_id", "") if native_lease else "",
            "reconciled": reconciled,
            "ready_receipt_path": ready_receipt_path,
            "payload": last_payload,
        }
    cleanup: dict[str, Any] | None = None
    if native_lease:
        cleanup = terminate_owned_process_tree(
            native_lease,
            lease_path=lease_path,
            host=host,
            port=port,
        )
    return {
        "ok": False,
        "state": "start_timeout_cleaned" if cleanup and cleanup.get("ok") else "start_timeout",
        "mode": mode,
        "url": agent_url(host, port),
        "session": session if mode == "wsl_tmux" else "",
        "log_path": str(log_path),
        "lease_path": str(lease_path) if native_lease else "",
        "lease_id": native_lease.get("lease_id", "") if native_lease else "",
        "reconciled": reconciled,
        "payload": last_payload,
        "cleanup": cleanup,
    }

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ensure the Skill Arbiter NullClaw loopback agent is running.")
    parser.add_argument("--host", default=DEFAULT_AGENT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_AGENT_PORT)
    parser.add_argument("--session", default=DEFAULT_SESSION, help="tmux session name for WSL detached startup")
    parser.add_argument("--log-path", type=Path, default=None)
    parser.add_argument("--lease-path", type=Path, default=None)
    parser.add_argument("--owner-id", default=None, help="Owning task/session identity recorded in the detached-process lease")
    parser.add_argument("--status-only", action="store_true", help="Report status without starting the agent")
    parser.add_argument("--wait-seconds", type=float, default=5.0)
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    result = ensure_agent(
        host=args.host,
        port=args.port,
        session=args.session,
        log_path=args.log_path,
        lease_path=args.lease_path,
        owner_id=args.owner_id,
        start=not args.status_only,
        wait_seconds=args.wait_seconds,
    )
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(f"{result['state']}: {result['url']}")
        if result.get("log_path"):
            print(f"log: {result['log_path']}")
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
