#!/usr/bin/env python3
"""Windowless Windows process-policy guard for Skill Arbiter.

The scheduled-task entrypoint is ``pythonw.exe`` directly. No PowerShell,
``cmd.exe``, console host, or wrapper process is required for the lifetime of
the guard. A named mutex enforces one live guard per interactive session and a
named event provides a cooperative stop path.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import sys
import time
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from skill_arbiter.process_policy_db import ensure_initialized, enforce_denied_processes, status


DEFAULT_MUTEX_NAME = r"Local\SkillArbiter.ProcessPolicyGuard.Singleton"
DEFAULT_STOP_EVENT_NAME = r"Local\SkillArbiter.ProcessPolicyGuard.Stop"
ERROR_ALREADY_EXISTS = 183
EVENT_MODIFY_STATE = 0x0002
SYNCHRONIZE = 0x00100000
WAIT_OBJECT_0 = 0
WAIT_TIMEOUT = 258


def atomic_write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def append_event(path: Path | None, event: str, **fields: object) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size >= 4 * 1024 * 1024:
        rotated = path.with_suffix(path.suffix + ".1")
        rotated.unlink(missing_ok=True)
        os.replace(path, rotated)
    payload = {
        "timestamp_ms": int(time.time() * 1000),
        "event": event,
        "pid": os.getpid(),
        **fields,
    }
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True, separators=(",", ":")) + "\n")


class GuardControl:
    """Cross-platform facade; Windows uses kernel objects, tests use no-op waits."""

    acquired = True

    def wait_for_stop(self, timeout_seconds: float) -> bool:
        time.sleep(max(0.0, timeout_seconds))
        return False

    def close(self) -> None:
        return

    @classmethod
    def request_stop(cls, _event_name: str) -> bool:
        return False


class WindowsGuardControl(GuardControl):
    def __init__(self, mutex_name: str, stop_event_name: str) -> None:
        from ctypes import wintypes

        self._kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        self._kernel32.CreateMutexW.restype = wintypes.HANDLE
        self._kernel32.ReleaseMutex.argtypes = [wintypes.HANDLE]
        self._kernel32.ReleaseMutex.restype = wintypes.BOOL
        self._kernel32.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
        self._kernel32.CreateEventW.restype = wintypes.HANDLE
        self._kernel32.ResetEvent.argtypes = [wintypes.HANDLE]
        self._kernel32.ResetEvent.restype = wintypes.BOOL
        self._kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        self._kernel32.WaitForSingleObject.restype = wintypes.DWORD
        self._kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        self._kernel32.CloseHandle.restype = wintypes.BOOL

        ctypes.set_last_error(0)
        self._mutex = self._kernel32.CreateMutexW(None, True, mutex_name)
        if not self._mutex:
            raise OSError(ctypes.get_last_error(), "CreateMutexW failed")
        self.acquired = ctypes.get_last_error() != ERROR_ALREADY_EXISTS
        if not self.acquired:
            self._kernel32.CloseHandle(self._mutex)
            self._mutex = None
            self._stop_event = None
            return

        self._stop_event = self._kernel32.CreateEventW(None, True, False, stop_event_name)
        if not self._stop_event:
            self._kernel32.ReleaseMutex(self._mutex)
            self._kernel32.CloseHandle(self._mutex)
            self._mutex = None
            raise OSError(ctypes.get_last_error(), "CreateEventW failed")
        self._kernel32.ResetEvent(self._stop_event)

    def wait_for_stop(self, timeout_seconds: float) -> bool:
        if not self._stop_event:
            return False
        timeout_ms = max(0, min(0xFFFFFFFE, int(timeout_seconds * 1000)))
        result = int(self._kernel32.WaitForSingleObject(self._stop_event, timeout_ms))
        if result == WAIT_OBJECT_0:
            return True
        if result == WAIT_TIMEOUT:
            return False
        raise OSError(ctypes.get_last_error(), f"WaitForSingleObject failed: {result}")

    def close(self) -> None:
        if self._stop_event:
            self._kernel32.CloseHandle(self._stop_event)
            self._stop_event = None
        if self._mutex:
            self._kernel32.ReleaseMutex(self._mutex)
            self._kernel32.CloseHandle(self._mutex)
            self._mutex = None

    @classmethod
    def request_stop(cls, event_name: str) -> bool:
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenEventW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
        kernel32.OpenEventW.restype = wintypes.HANDLE
        kernel32.SetEvent.argtypes = [wintypes.HANDLE]
        kernel32.SetEvent.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL
        handle = kernel32.OpenEventW(EVENT_MODIFY_STATE | SYNCHRONIZE, False, event_name)
        if not handle:
            return False
        try:
            return bool(kernel32.SetEvent(handle))
        finally:
            kernel32.CloseHandle(handle)


def create_guard_control(mutex_name: str, stop_event_name: str) -> GuardControl:
    if sys.platform == "win32":
        return WindowsGuardControl(mutex_name, stop_event_name)
    return GuardControl()


def write_json(path: Path, payload: dict) -> None:
    """Compatibility alias retained for existing callers/tests."""

    atomic_write_json(path, payload)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Enforce Skill Arbiter process policy from Windows startup")
    parser.add_argument("--once", action="store_true", help="Run one enforcement pass and exit")
    parser.add_argument("--request-stop", action="store_true", help="Signal the running guard to stop cleanly")
    parser.add_argument("--interval-seconds", type=float, default=2.0)
    parser.add_argument("--heartbeat-seconds", type=float, default=60.0)
    parser.add_argument("--json-out", default="")
    parser.add_argument("--log-file", default="")
    parser.add_argument("--mutex-name", default=DEFAULT_MUTEX_NAME)
    parser.add_argument("--stop-event-name", default=DEFAULT_STOP_EVENT_NAME)
    parser.add_argument("--dry-run", action="store_true")
    return parser


def run_enforcement_pass(db_path: Path, *, passes: int, dry_run: bool) -> tuple[dict, bool]:
    try:
        enforcement = enforce_denied_processes(dry_run=dry_run, path=db_path)
        policy_status = status(path=db_path, include_integrity=False)
        ok = True
    except Exception as exc:  # noqa: BLE001 - persistent guard must report and continue after transient failures.
        enforcement = {
            "available": False,
            "dry_run": dry_run,
            "actions": [],
            "remaining": {},
            "error": str(exc),
            "error_type": type(exc).__name__,
        }
        policy_status = {"error": str(exc), "error_type": type(exc).__name__}
        ok = False
    return (
        {
            "schema": "skill-arbiter.process-policy-guard-status.v2",
            "generated_at_ms": int(time.time() * 1000),
            "pid": os.getpid(),
            "state": "running",
            "database": str(db_path),
            "passes": passes,
            "dry_run": dry_run,
            "enforcement": enforcement,
            "status": policy_status,
        },
        ok,
    )


def state_fingerprint(payload: dict) -> str:
    stable = {
        "dry_run": payload.get("dry_run"),
        "enforcement": payload.get("enforcement"),
        "status": payload.get("status"),
    }
    return json.dumps(stable, sort_keys=True, ensure_ascii=True, default=str)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    log_path = Path(args.log_file).expanduser() if args.log_file else None
    json_path = Path(args.json_out).expanduser() if args.json_out else None

    if args.request_stop:
        stopped = WindowsGuardControl.request_stop(args.stop_event_name) if sys.platform == "win32" else False
        append_event(log_path, "stop_requested", signaled=stopped)
        return 0 if stopped else 2

    if args.interval_seconds <= 0 or args.heartbeat_seconds <= 0:
        raise SystemExit("intervals must be greater than zero")

    control: GuardControl | None = None
    if not args.once:
        control = create_guard_control(args.mutex_name, args.stop_event_name)
        if not control.acquired:
            append_event(log_path, "duplicate_instance_rejected")
            return 0

    db_path = ensure_initialized()
    passes = 0
    last_payload: dict = {}
    last_fingerprint = ""
    last_status_write = 0.0
    stop_reason = "once"
    append_event(log_path, "guard_started", database=str(db_path), interval_seconds=args.interval_seconds)
    try:
        while True:
            passes += 1
            last_payload, ok = run_enforcement_pass(db_path, passes=passes, dry_run=bool(args.dry_run))
            fingerprint = state_fingerprint(last_payload)
            now = time.monotonic()
            has_actions = bool(last_payload.get("enforcement", {}).get("actions"))
            should_write = (
                not last_fingerprint
                or fingerprint != last_fingerprint
                or has_actions
                or now - last_status_write >= float(args.heartbeat_seconds)
            )
            if json_path is not None and should_write:
                atomic_write_json(json_path, last_payload)
                last_status_write = now
            if fingerprint != last_fingerprint or has_actions:
                append_event(
                    log_path,
                    "enforcement_state",
                    ok=ok,
                    passes=passes,
                    actions=len(last_payload.get("enforcement", {}).get("actions", [])),
                )
            last_fingerprint = fingerprint

            if args.once:
                if json_path is not None and not should_write:
                    atomic_write_json(json_path, last_payload)
                print(json.dumps(last_payload, indent=2, ensure_ascii=True))
                return 0 if ok else 1
            if control is not None and control.wait_for_stop(max(0.5, float(args.interval_seconds))):
                stop_reason = "stop_event"
                break
    except KeyboardInterrupt:
        stop_reason = "keyboard_interrupt"
    finally:
        if control is not None:
            control.close()

    stopped_payload = {
        **last_payload,
        "generated_at_ms": int(time.time() * 1000),
        "state": "stopped",
        "stop_reason": stop_reason,
        "passes": passes,
    }
    if json_path is not None:
        atomic_write_json(json_path, stopped_payload)
    append_event(log_path, "guard_stopped", reason=stop_reason, passes=passes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
