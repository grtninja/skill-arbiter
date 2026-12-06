"""Tests for skill_arbiter.process_job (Windows Job Object ownership).

The Win32 API is exercised through a fake kernel32 so the logic is fully
testable on Linux. Real Windows behavior (actual process trees, real
handles) is covered by the explicit Windows acceptance lane per #31, not
by this suite.
"""

from __future__ import annotations

import ctypes
import struct
from typing import Any

import pytest

from skill_arbiter import process_job
from skill_arbiter.process_job import JobObjectError


class _FakeKernel32:
    """In-memory model of the subset of kernel32 used by process_job."""

    def __init__(self) -> None:
        self.jobs: dict[str, dict[str, Any]] = {}
        self.calls: list[tuple[Any, ...]] = []
        self.last_error = 0
        self._next_handle = 100
        self.fail_assign = False
        self.fail_create = False

    def get_last_error(self) -> int:
        return self.last_error

    def OpenJobObjectW(self, access: int, inherit: bool, name: str) -> int:
        self.calls.append(("OpenJobObjectW", name))
        job = self.jobs.get(name)
        return job["handle"] if job else 0

    def CreateJobObjectW(self, attrs: Any, name: str) -> int:
        self.calls.append(("CreateJobObjectW", name))
        if self.fail_create:
            self.last_error = 8
            return 0
        existing = self.jobs.get(name)
        if existing is not None:
            # Atomic collision: the real API returns a handle to the
            # pre-existing job and reports ERROR_ALREADY_EXISTS.
            self.last_error = 183
            return existing["handle"]
        handle = self._next_handle
        self._next_handle += 1
        self.jobs[name] = {"handle": handle, "members": set()}
        self.last_error = 0
        return handle

    def OpenProcess(self, access: int, inherit: bool, pid: int) -> int:
        self.calls.append(("OpenProcess", pid))
        return 5000 + int(pid)

    def _job_for_handle(self, job_handle: int) -> dict[str, Any] | None:
        for job in self.jobs.values():
            if job["handle"] == job_handle:
                return job
        return None

    def AssignProcessToJobObject(self, job_handle: int, proc_handle: int) -> bool:
        self.calls.append(("AssignProcessToJobObject", job_handle, proc_handle))
        if self.fail_assign:
            self.last_error = 5
            return False
        job = self._job_for_handle(job_handle)
        if job is None:
            self.last_error = 6
            return False
        job["members"].add(int(proc_handle) - 5000)
        return True

    def IsProcessInJob(self, proc_handle: int, job_handle: int, result_ptr: Any) -> bool:
        job = self._job_for_handle(job_handle)
        if job is None:
            self.last_error = 6
            return False
        result_ptr.contents.value = (int(proc_handle) - 5000) in job["members"]
        return True

    def TerminateJobObject(self, job_handle: int, code: int) -> bool:
        self.calls.append(("TerminateJobObject", job_handle, code))
        job = self._job_for_handle(job_handle)
        if job is None:
            self.last_error = 6
            return False
        job["members"].clear()
        return True

    def QueryInformationJobObject(
        self,
        job_handle: int,
        info_class: int,
        buf: Any,
        buf_len: int,
        returned_ptr: Any,
    ) -> bool:
        job = self._job_for_handle(job_handle)
        if job is None:
            self.last_error = 6
            return False
        members = sorted(job["members"])
        entry = ctypes.sizeof(ctypes.c_void_p)
        listed = min(len(members), max(0, (buf_len - 8) // entry))
        struct.pack_into("<II", buf, 0, len(members), listed)
        for index, pid in enumerate(members[:listed]):
            struct.pack_into("<Q", buf, 8 + index * entry, pid)
        returned_ptr.contents.value = 8 + listed * entry
        return True

    def CloseHandle(self, handle: int) -> bool:
        self.calls.append(("CloseHandle", handle))
        return True


@pytest.fixture()
def fake_kernel32(monkeypatch: pytest.MonkeyPatch) -> _FakeKernel32:
    fake = _FakeKernel32()
    monkeypatch.setattr(process_job, "_is_windows", lambda: True)
    monkeypatch.setattr(process_job, "_load_kernel32", lambda: (fake, fake.get_last_error))
    return fake


def test_job_name_for_lease_is_deterministic_and_namespaced() -> None:
    name = process_job.job_name_for_lease("6f8a2b1c-4d3e-4f5a-9a1b-2c3d4e5f6a7b")
    assert name == r"Local\skill-arbiter-job-6f8a2b1c-4d3e-4f5a-9a1b-2c3d4e5f6a7b"
    assert process_job.job_name_for_lease("lease-1") == process_job.job_name_for_lease("lease-1")


@pytest.mark.parametrize("bad_id", ["", "../evil", "a" * 200, "has space", "semi;colon"])
def test_job_name_for_lease_rejects_unsafe_ids(bad_id: str) -> None:
    with pytest.raises(ValueError):
        process_job.job_name_for_lease(bad_id)


def test_job_apis_raise_on_non_windows() -> None:
    assert process_job.job_ownership_supported() is False
    with pytest.raises(JobObjectError):
        process_job.create_job_for_pid(1234, "whatever")
    with pytest.raises(JobObjectError):
        process_job.open_job("whatever")


def test_create_job_assigns_pid(fake_kernel32: _FakeKernel32) -> None:
    assert process_job.job_ownership_supported() is True
    name = process_job.job_name_for_lease("lease-1")
    job = process_job.create_job_for_pid(4321, name)
    try:
        assert fake_kernel32.jobs[name]["members"] == {4321}
        assert job.contains_pid(4321) is True
        assert job.contains_pid(9999) is False
    finally:
        job.close()
    assert ("CloseHandle", fake_kernel32.jobs[name]["handle"]) in fake_kernel32.calls


def test_create_job_refuses_preexisting_name(fake_kernel32: _FakeKernel32) -> None:
    name = process_job.job_name_for_lease("lease-1")
    fake_kernel32.jobs[name] = {"handle": 777, "members": {9999}}
    with pytest.raises(JobObjectError, match="refusing to adopt"):
        process_job.create_job_for_pid(4321, name)
    # The pre-existing job is untouched and its borrowed handle was closed.
    assert fake_kernel32.jobs[name]["members"] == {9999}
    assert ("CloseHandle", 777) in fake_kernel32.calls
    # The child was never assigned into the foreign job.
    assert 4321 not in fake_kernel32.jobs[name]["members"]


def test_create_job_failure_raises(fake_kernel32: _FakeKernel32) -> None:
    fake_kernel32.fail_create = True
    with pytest.raises(JobObjectError, match="CreateJobObjectW"):
        process_job.create_job_for_pid(4321, process_job.job_name_for_lease("lease-1"))


def test_assign_failure_closes_job_and_raises(fake_kernel32: _FakeKernel32) -> None:
    fake_kernel32.fail_assign = True
    name = process_job.job_name_for_lease("lease-1")
    with pytest.raises(JobObjectError, match="AssignProcessToJobObject"):
        process_job.create_job_for_pid(4321, name)
    handle = fake_kernel32.jobs[name]["handle"]
    assert ("CloseHandle", handle) in fake_kernel32.calls
    assert fake_kernel32.jobs[name]["members"] == set()


def test_terminate_empties_job_atomically(fake_kernel32: _FakeKernel32) -> None:
    name = process_job.job_name_for_lease("lease-1")
    job = process_job.create_job_for_pid(4321, name)
    job.assign_pid(4322)
    try:
        result = job.terminate(wait_seconds=1.0)
    finally:
        job.close()
    assert result["terminated_pids"] == [4321, 4322]
    assert result["remaining_pids"] == []
    assert result["issues"] == []
    assert ("TerminateJobObject", fake_kernel32.jobs[name]["handle"], 1) in fake_kernel32.calls


def test_process_ids_retries_on_more_data(fake_kernel32: _FakeKernel32) -> None:
    name = process_job.job_name_for_lease("lease-1")
    job = process_job.create_job_for_pid(4321, name)
    try:
        fake_kernel32.jobs[name]["members"] = set(range(2000, 3500)) | {4321}
        real_query = fake_kernel32.QueryInformationJobObject
        calls = {"n": 0}

        def flaky_query(job_handle: int, info_class: int, buf: Any, buf_len: int, returned_ptr: Any) -> bool:
            calls["n"] += 1
            if calls["n"] == 1:
                # First attempt: buffer too small; the query still names its
                # shortfall via the header counts for resizing.
                struct.pack_into("<II", buf, 0, 1501, 0)
                fake_kernel32.last_error = 234  # ERROR_MORE_DATA
                return False
            return real_query(job_handle, info_class, buf, buf_len, returned_ptr)

        fake_kernel32.QueryInformationJobObject = flaky_query  # type: ignore[method-assign]
        assigned, pids, truncated = job.process_ids()
    finally:
        job.close()
    assert calls["n"] == 2
    assert assigned == 1501
    assert sorted(pids) == sorted(range(2000, 3500)) + [4321]
    assert truncated is False


def test_process_ids_raises_on_unexpected_query_failure(fake_kernel32: _FakeKernel32) -> None:
    name = process_job.job_name_for_lease("lease-1")
    job = process_job.create_job_for_pid(4321, name)
    try:
        def denied(job_handle: int, info_class: int, buf: Any, buf_len: int, returned_ptr: Any) -> bool:
            fake_kernel32.last_error = 5  # ACCESS_DENIED, not ERROR_MORE_DATA
            return False

        fake_kernel32.QueryInformationJobObject = denied  # type: ignore[method-assign]
        with pytest.raises(JobObjectError, match="Win32 error 5"):
            job.process_ids()
    finally:
        job.close()


def test_open_job_missing_raises(fake_kernel32: _FakeKernel32) -> None:
    with pytest.raises(JobObjectError, match="OpenJobObjectW"):
        process_job.open_job(process_job.job_name_for_lease("nope"))


def test_open_job_roundtrip(fake_kernel32: _FakeKernel32) -> None:
    name = process_job.job_name_for_lease("lease-1")
    created = process_job.create_job_for_pid(4321, name)
    created.close()
    with process_job.open_job(name) as reopened:
        assert reopened.contains_pid(4321) is True
        result = reopened.terminate(wait_seconds=1.0)
    assert result["remaining_pids"] == []
