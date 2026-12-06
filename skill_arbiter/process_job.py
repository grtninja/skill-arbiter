"""Windows Job Object ownership for spawned process trees.

Quick-win implementation of the cleanup half of #31: replace the racy psutil
descendant-tree cleanup (enumerate children, then kill them one by one) with a
kernel-enforced ownership boundary. A spawned process is assigned to a
private Windows Job Object; cleanup terminates the job atomically with
``TerminateJobObject``. The OS owns the tree, so there is no
capture-then-kill enumeration race and no orphan window between tree capture
and signaling.

Deliberate quick-win boundaries (the issue's full suspended-launch design
is follow-up work, not this change):

- ctypes only: no pywin32 dependency, matching the existing
  ``_WindowsStableProcessSignal`` pattern in
  ``scripts/ensure_nullclaw_agent.py``.
- The job is NOT created with ``KILL_ON_JOB_CLOSE``. The spawner is a
  one-shot script that exits after launch; kill-on-close fires when the
  *last* job handle closes, which would reap the resident detached child.
  Atomic kill is delivered by ``TerminateJobObject`` at cleanup time
  instead; a persistent supervisor handle would be required to make
  kill-on-close safe.
- Descendants cannot escape: breakaway limit flags are never set, so
  ``CREATE_BREAKAWAY_FROM_JOB`` is ignored and children stay in the job.
  Cleanup verifies ``IsProcessInJob`` for the verified root PID before
  terminating, so a breakaway attempt is detected and reported instead of
  silently killing an unrelated tree.
- The window between process creation and job assignment is narrowed to
  the microseconds after ``Popen`` returns; every descendant spawned after
  assignment is captured by the job automatically.

The module imports cleanly on non-Windows platforms; every entry point
raises :class:`JobObjectError` there instead of touching the Win32 API.
"""

from __future__ import annotations

import ctypes
import os
import re
import time
from typing import Any, Callable

_JOB_NAMESPACE = "Local\\"
JOB_OBJECT_NAME_PREFIX = "skill-arbiter-job-"
# Same identifier discipline as the lease id it is derived from: bounded and
# filename-safe, so the job name can never smuggle a path or namespace hop.
_LEASE_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")

# JOBOBJECTINFOCLASS value for JobObjectBasicProcessIdList.
_JOBOBJECT_BASIC_PROCESS_ID_LIST = 3

# Win32 error codes consulted by the fail-closed paths below.
_ERROR_ALREADY_EXISTS = 183
_ERROR_MORE_DATA = 234

_MAX_JOB_PID_LIST = 1024

# Job object desired-access rights.
_JOB_OBJECT_ASSIGN_PROCESS = 0x0001
_JOB_OBJECT_QUERY = 0x0004
_JOB_OBJECT_TERMINATE = 0x0008

# Process rights needed for assignment and membership checks.
_PROCESS_TERMINATE = 0x0001
_PROCESS_SET_QUOTA = 0x0100
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_SYNCHRONIZE = 0x00100000

_MAX_JOB_PID_LIST = 1024


class JobObjectError(OSError):
    """A Windows Job Object operation failed, was refused, or is unsupported."""


def _is_windows() -> bool:
    # Indirection (rather than reading os.name at each call site) so tests
    # can simulate Windows without mutating the global os module, which
    # would break pathlib's platform dispatch on POSIX hosts.
    return os.name == "nt"


def job_ownership_supported() -> bool:
    """True only on native Windows, the single platform with Job Objects."""
    return _is_windows()


def job_name_for_lease(lease_id: str) -> str:
    """Deterministic, non-secret job identity bound to a lease id.

    The lease id is already a validated, filename-safe identifier; the job
    name embeds it verbatim in the session-local namespace so cleanup can
    re-derive the expected name and refuse anything else.
    """
    candidate = str(lease_id).strip()
    if not _LEASE_ID_PATTERN.fullmatch(candidate):
        raise ValueError("lease_id must be a bounded filename-safe identifier")
    return f"{_JOB_NAMESPACE}{JOB_OBJECT_NAME_PREFIX}{candidate}"


def _load_kernel32() -> tuple[Any, Callable[[], int]]:
    """Return (kernel32, get_last_error) or raise JobObjectError."""
    if not _is_windows():
        raise JobObjectError("Windows Job Objects require os.name == 'nt'")
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
    kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    kernel32.OpenJobObjectW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.OpenJobObjectW.restype = wintypes.HANDLE
    kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.IsProcessInJob.argtypes = [wintypes.HANDLE, wintypes.HANDLE, ctypes.POINTER(wintypes.BOOL)]
    kernel32.IsProcessInJob.restype = wintypes.BOOL
    kernel32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel32.TerminateJobObject.restype = wintypes.BOOL
    kernel32.QueryInformationJobObject.argtypes = [
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.LPVOID,
        wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
    ]
    kernel32.QueryInformationJobObject.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    return kernel32, ctypes.get_last_error


class WindowsJob:
    """An open handle to a private Windows Job Object."""

    def __init__(self, name: str, handle: Any, kernel32: Any, get_last_error: Callable[[], int]) -> None:
        self.name = name
        self._handle = handle
        self._kernel32 = kernel32
        self._get_last_error = get_last_error
        self._closed = False

    def _fail(self, operation: str) -> JobObjectError:
        return JobObjectError(f"{operation} failed (Win32 error {int(self._get_last_error())})")

    def _open_process(self, pid: int, access: int) -> Any:
        handle = self._kernel32.OpenProcess(access, False, int(pid))
        if not handle:
            raise self._fail(f"OpenProcess(pid={int(pid)})")
        return handle

    def assign_pid(self, pid: int) -> None:
        """Assign a live process to this job. Raises JobObjectError on failure."""
        access = _PROCESS_TERMINATE | _PROCESS_SET_QUOTA | _PROCESS_QUERY_LIMITED_INFORMATION | _SYNCHRONIZE
        process = self._open_process(pid, access)
        try:
            if not self._kernel32.AssignProcessToJobObject(self._handle, process):
                raise self._fail(f"AssignProcessToJobObject(pid={int(pid)})")
        finally:
            self._kernel32.CloseHandle(process)

    def contains_pid(self, pid: int) -> bool:
        """True only if the pid is verifiably a member of this job."""
        from ctypes import wintypes

        access = _PROCESS_QUERY_LIMITED_INFORMATION | _SYNCHRONIZE
        try:
            process = self._open_process(pid, access)
        except JobObjectError:
            # Gone or inaccessible: not verifiably in the job.
            return False
        try:
            result = wintypes.BOOL(False)
            if not self._kernel32.IsProcessInJob(process, self._handle, ctypes.pointer(result)):
                raise self._fail(f"IsProcessInJob(pid={int(pid)})")
            return bool(result.value)
        finally:
            self._kernel32.CloseHandle(process)

    def process_ids(self) -> tuple[int, list[int], bool]:
        """Return (assigned_count, listed_pids, truncated).

        Grows the PID buffer and retries when the job reports
        ERROR_MORE_DATA, so a runaway tree never silently falls back to
        racy enumeration: large trees stay fully owned and reaped.
        """
        from ctypes import wintypes

        entry_size = ctypes.sizeof(ctypes.c_void_p)
        capacity = _MAX_JOB_PID_LIST
        last_error = 0
        for _attempt in range(4):
            buffer_size = 8 + capacity * entry_size
            buffer = ctypes.create_string_buffer(buffer_size)
            returned = wintypes.DWORD(0)
            ok = self._kernel32.QueryInformationJobObject(
                self._handle,
                _JOBOBJECT_BASIC_PROCESS_ID_LIST,
                buffer,
                buffer_size,
                ctypes.pointer(returned),
            )
            if ok:
                raw = bytes(buffer.raw)
                assigned = int.from_bytes(raw[0:4], "little")
                listed = int.from_bytes(raw[4:8], "little")
                pids = [
                    int.from_bytes(raw[8 + i * entry_size : 8 + (i + 1) * entry_size], "little")
                    for i in range(min(listed, capacity))
                ]
                return assigned, pids, listed < assigned
            last_error = int(self._get_last_error())
            if last_error != _ERROR_MORE_DATA:
                break
            # The query names its own shortfall: grow from the reported
            # assigned count when the header was populated, else double.
            header_assigned = int.from_bytes(bytes(buffer.raw)[0:4], "little")
            grown = max(capacity * 2, header_assigned + 64)
            capacity = grown if grown > capacity else capacity * 2
        raise JobObjectError(
            "QueryInformationJobObject(JobObjectBasicProcessIdList) failed "
            f"(Win32 error {last_error})"
        )

    def terminate(self, wait_seconds: float = 5.0) -> dict[str, Any]:
        """Atomically terminate every process in the job and wait for exit.

        Returns {"terminated_pids", "remaining_pids", "issues"}.
        """
        issues: list[str] = []
        _assigned, before, truncated = self.process_ids()
        terminated_pids = sorted(set(before))
        if truncated:
            issues.append("job_pid_list_truncated")
        if not self._kernel32.TerminateJobObject(self._handle, 1):
            raise self._fail("TerminateJobObject")
        deadline = time.monotonic() + max(0.1, float(wait_seconds))
        remaining_pids = terminated_pids
        while True:
            assigned, current, _truncated = self.process_ids()
            if assigned == 0:
                remaining_pids = []
                break
            remaining_pids = sorted(set(current))
            if time.monotonic() >= deadline:
                issues.append(f"job_not_empty_after_terminate:remaining={len(remaining_pids)}")
                break
            time.sleep(0.05)
        return {
            "terminated_pids": terminated_pids,
            "remaining_pids": remaining_pids,
            "issues": issues,
        }

    def close(self) -> None:
        handle, self._handle = self._handle, None
        if handle and not self._closed:
            self._closed = True
            self._kernel32.CloseHandle(handle)

    def __enter__(self) -> "WindowsJob":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()


def create_job_for_pid(pid: int, name: str) -> WindowsJob:
    """Create a private job object and assign pid to it, failing closed.

    Refuses to adopt a pre-existing job with the same name: a collision
    means ambiguous ownership, so the caller must reap the child instead.

    The collision check is atomic — it reads the create call's own
    last-error result (ERROR_ALREADY_EXISTS) rather than a racy preflight
    probe, so a same-session process creating this name concurrently
    cannot trick cleanup into terminating an unrelated job.
    """
    kernel32, get_last_error = _load_kernel32()
    handle = kernel32.CreateJobObjectW(None, name)
    if not handle:
        raise JobObjectError(f"CreateJobObjectW failed (Win32 error {int(get_last_error())})")
    if int(get_last_error()) == _ERROR_ALREADY_EXISTS:
        # The returned handle refers to the pre-existing job: close it and
        # refuse to adopt. Never assign our child into someone else's job.
        kernel32.CloseHandle(handle)
        raise JobObjectError(f"job object already exists, refusing to adopt: {name}")
    job = WindowsJob(name, handle, kernel32, get_last_error)
    try:
        job.assign_pid(pid)
    except Exception:
        job.close()
        raise
    return job


def open_job(name: str) -> WindowsJob:
    """Open an existing job object with terminate/query rights."""
    kernel32, get_last_error = _load_kernel32()
    handle = kernel32.OpenJobObjectW(_JOB_OBJECT_TERMINATE | _JOB_OBJECT_QUERY, False, name)
    if not handle:
        raise JobObjectError(f"OpenJobObjectW failed for {name} (Win32 error {int(get_last_error())})")
    return WindowsJob(name, handle, kernel32, get_last_error)
