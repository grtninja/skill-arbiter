#!/usr/bin/env python3
"""Arbitrate Codex skills one-by-one and quarantine noisy entries."""

from __future__ import annotations

import argparse
import ctypes
import stat
import json
import ntpath
import re
import shutil
import hashlib
import os
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable, Iterable

from supply_chain_guard import scan_skill_dir_content, scan_skill_tree, summarize_findings
from skill_arbiter.process_policy_db import enforce_subprocess_policy

DEFAULT_SKILLS_HOME = Path.home() / ".codex" / "skills"
CURATED_PATH = Path("skills/.curated")
DEFAULT_REPO = "https://github.com/openai/skills.git"
MAX_ALLOWED_RG_LIMIT = 3
SKILL_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
DEFAULT_IMMUTABLE_FILE = ".immutable.local"
THIRD_PARTY_SKILL_ROW_RE = re.compile(r"^\|\s*`(?P<skill>[^`]+)`\s*\|")


@dataclass
class ArbitrationResult:
    """One skill arbitration result row."""

    skill: str
    installed: bool
    samples: list[int]
    max_rg: int
    persistent_nonzero: bool
    action: str
    note: str = ""
    baseline_samples: list[int] = field(default_factory=list)
    raw_samples: list[int] = field(default_factory=list)
    baseline_max: int = 0
    raw_max_rg: int = 0
    raw_persistent_nonzero: bool = False
    supply_chain_blocked: bool = False
    supply_chain_codes: list[str] = field(default_factory=list)


def run(cmd: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Run a subprocess command and return completed process."""

    enforce_subprocess_policy(cmd)
    return subprocess.run(cmd, check=check, capture_output=True, text=True)


def rg_count_windows() -> int:
    """Return current rg.exe process count on Windows hosts."""

    out = run(
        [
            "powershell.exe",
            "-NoProfile",
            "-WindowStyle",
            "Hidden",
            "-Command",
            "(Get-Process rg -ErrorAction SilentlyContinue | Measure-Object).Count",
        ],
        check=False,
    ).stdout.strip()
    digits = "".join(ch for ch in out if ch.isdigit())
    return int(digits or "0")


def kill_rg_windows() -> None:
    """Kill rg.exe processes on Windows hosts."""

    run(
        [
            "powershell.exe",
            "-NoProfile",
            "-WindowStyle",
            "Hidden",
            "-Command",
            '$ErrorActionPreference="SilentlyContinue"; Get-Process rg | Stop-Process -Force',
        ],
        check=False,
    )


def maybe_kill_rg_windows(*, preserve_existing_rg: bool) -> None:
    """Kill rg.exe only when the operator explicitly chose the legacy cleanup path."""

    if not preserve_existing_rg:
        kill_rg_windows()


def sample_counter(window_s: int) -> list[int]:
    """Sample rg process count once per second for the requested window."""

    values: list[int] = []
    for _ in range(max(window_s, 1)):
        values.append(rg_count_windows())
        time.sleep(1)
    return values


def normalize_samples(raw_samples: list[int], baseline_max: int) -> list[int]:
    """Normalize samples against baseline rg activity."""

    floor = max(baseline_max, 0)
    return [max(value - floor, 0) for value in raw_samples]


def has_persistent_nonzero(samples: Iterable[int], threshold_s: int) -> bool:
    """Return True when nonzero samples persist for threshold duration."""

    streak = 0
    for value in samples:
        if value > 0:
            streak += 1
            if streak >= threshold_s:
                return True
        else:
            streak = 0
    return False


def require_valid_skill_name(name: str) -> None:
    """Enforce conservative skill names to block path traversal input."""

    if not SKILL_NAME_RE.fullmatch(name):
        raise ValueError(f"Invalid skill name: {name!r}")


def require_valid_blacklist_name(name: str) -> None:
    """Require a file-name-like blacklist value under destination root."""

    if not isinstance(name, str) or not name or len(name) > 255:
        raise ValueError("Control file must be a non-empty filename under --dest")
    if name in {".", ".."} or name[-1:] in {" ", "."}:
        raise ValueError("Control file must be a direct filename under --dest")
    if any(character in name for character in ("/", "\\", ":", "\x00", "<", ">", '"', "|", "?", "*")):
        raise ValueError("Control file must be a Windows-safe filename under --dest")
    windows_stem = name.split(".", 1)[0].rstrip(" .").upper()
    reserved = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
    if windows_stem in reserved:
        raise ValueError("Control file cannot use a reserved Windows device name")


def require_non_symlink_path(path: Path, label: str) -> None:
    """Reject symlinked control files to prevent unintended writes."""

    if path.is_symlink():
        raise ValueError(f"{label} cannot be a symlink: {path}")


MAX_SKILL_FILES = 512
MAX_SKILL_BYTES = 32 * 1024 * 1024
_FILE_ATTRIBUTE_REPARSE_POINT = 0x400
_WINDOWS_FILE_FLAG_OPEN_REPARSE_POINT = 0x00200000
_WINDOWS_FILE_FLAG_BACKUP_SEMANTICS = 0x02000000
_WINDOWS_OBJ_CASE_INSENSITIVE = 0x00000040
_WINDOWS_OBJ_DONT_REPARSE = 0x00001000
_WINDOWS_FILE_OPEN_REPARSE_POINT = 0x00200000
_WINDOWS_FILE_SYNCHRONOUS_IO_NONALERT = 0x00000020
_WINDOWS_FILE_NON_DIRECTORY_FILE = 0x00000040
_WINDOWS_FILE_OPEN = 0x00000001
_WINDOWS_FILE_CREATE = 0x00000002
_WINDOWS_FILE_OPENED = 0x00000001
_WINDOWS_FILE_CREATED = 0x00000002
_WINDOWS_STATUS_OBJECT_NAME_COLLISION = 0xC0000035
_WINDOWS_STATUS_OBJECT_NAME_NOT_FOUND = 0xC0000034
_WINDOWS_STATUS_OBJECT_PATH_NOT_FOUND = 0xC000003A


def _is_link_or_reparse(path: Path) -> bool:
    """Return true for any link/reparse object without traversing it."""
    return path.is_symlink() or bool(
        getattr(path.lstat(), "st_file_attributes", 0) & _FILE_ATTRIBUTE_REPARSE_POINT
    )


def _validate_inventory_relative_path(relative: Path, seen_casefolded: set[str]) -> None:
    """Fail closed on Windows-unsafe names and case-insensitive collisions."""
    text = relative.as_posix()
    folded = text.casefold()
    if (
        relative.is_absolute()
        or not text
        or text.startswith(("//", "\\\\", "\\\\?\\", "\\\\.\\"))
        or ":" in text
        or folded in seen_casefolded
    ):
        raise ValueError(f"unsafe or case-colliding path: {relative}")
    seen_casefolded.add(folded)


def _tree_inventory(source: Path) -> tuple[list[Path], int]:
    """Inventory a source tree without following links or reparse points."""
    source = source.absolute()
    if _is_link_or_reparse(source):
        raise ValueError("skill source cannot be link or reparse point")

    rows: list[Path] = []
    seen_casefolded: set[str] = set()
    total = 0
    stack = [source]
    while stack:
        parent = stack.pop()
        if _is_link_or_reparse(parent):
            raise ValueError(f"nested link/reparse denied: {parent}")
        with os.scandir(parent) as entries:
            for entry in entries:
                path = Path(entry.path)
                try:
                    relative = path.absolute().relative_to(source)
                except ValueError as exc:
                    raise ValueError(f"source tree descendant escape denied: {path}") from exc
                if _is_link_or_reparse(path):
                    raise ValueError(f"nested link/reparse denied: {relative}")
                _validate_inventory_relative_path(relative, seen_casefolded)
                if entry.is_dir(follow_symlinks=False):
                    stack.append(path)
                elif entry.is_file(follow_symlinks=False):
                    total += path.lstat().st_size
                    rows.append(path)
                    if len(rows) > MAX_SKILL_FILES or total > MAX_SKILL_BYTES:
                        raise ValueError("skill tree size/file-count ceiling exceeded")
                else:
                    raise ValueError(f"unsupported source tree entry: {relative}")
    return rows, total


def _tree_hash(source: Path) -> str:
    digest = hashlib.sha256()
    files, _ = _tree_inventory(source)
    for path in sorted(files, key=lambda item: item.relative_to(source).as_posix().casefold()):
        relative = path.relative_to(source).as_posix().encode("utf-8")
        digest.update(len(relative).to_bytes(4, "big"))
        digest.update(relative)
        contents = path.read_bytes()
        digest.update(len(contents).to_bytes(8, "big"))
        digest.update(contents)
    return digest.hexdigest()


def _validate_staged_skill(stage: Path, expected_hash: str) -> None:
    """Require identical preflighted content and a blocker-free staged admission scan."""
    if not (stage / "SKILL.md").is_file() or _tree_hash(stage) != expected_hash:
        raise ValueError("staged skill admission/hash validation failed")
    findings = scan_skill_dir_content(stage)
    if any(getattr(finding, "severity", "") == "blocker" for finding in findings):
        raise ValueError("staged skill admission validation failed")


def _path_identity(path: Path) -> tuple[int, int]:
    stat = path.lstat()
    return stat.st_dev, stat.st_ino


def _assert_nonreparse_chain(path: Path, label: str) -> Path:
    """Return an absolute path only when every existing component is direct."""
    absolute = path.absolute()
    current = Path(absolute.anchor)
    for part in absolute.parts[1:]:
        current = current / part
        if current.exists() and _is_link_or_reparse(current):
            raise ValueError(f"{label} contains link or reparse component: {current}")
    return absolute


def _assert_descendant(path: Path, root: Path, label: str) -> Path:
    path = _assert_nonreparse_chain(path, label)
    root = _assert_nonreparse_chain(root, "trusted skills root")
    try:
        path.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"{label} escapes trusted skills root: {path}") from exc
    return path


def _admit_skills_home(skills_home: Path, *, create: bool) -> tuple[Path, tuple[int, int]]:
    """Admit the caller-selected canonical skills root without resolving links."""
    home = _assert_nonreparse_chain(skills_home, "skills home")
    if not home.exists():
        if not create:
            raise ValueError(f"trusted skills home does not exist: {home}")
        parent = _assert_nonreparse_chain(home.parent, "skills home parent")
        parent.mkdir(parents=True, exist_ok=True)
        home.mkdir(exist_ok=False)
    if not home.is_dir() or _is_link_or_reparse(home):
        raise ValueError(f"skills home must be a direct directory: {home}")
    return home, _path_identity(home)


def _recheck_directory(path: Path, expected: tuple[int, int], label: str) -> None:
    _assert_nonreparse_chain(path, label)
    if not path.is_dir() or _is_link_or_reparse(path) or _path_identity(path) != expected:
        raise ValueError(f"{label} identity/reparse check failed: {path}")


def _safe_rmtree(path: Path, root: Path, expected: tuple[int, int], label: str) -> None:
    _assert_descendant(path, root, label)
    _recheck_directory(path, expected, label)
    shutil.rmtree(path)


def _admit_control_file(skills_home: Path, requested_name: str, label: str) -> Path:
    """Preflight a filename-only CLI control; handle admission remains authoritative."""
    require_valid_blacklist_name(requested_name)
    home, home_identity = _admit_skills_home(skills_home, create=False)
    path = _assert_descendant(home / requested_name, home, label)
    if path.parent != home or path.name != requested_name:
        raise ValueError(f"{label} must be a direct filename under --dest")
    _recheck_directory(home, home_identity, "trusted skills root")
    if path.exists() and _is_link_or_reparse(path):
        raise ValueError(f"{label} cannot be a link or reparse point: {path}")
    return path


@dataclass
class _ControlFileLease:
    """Pinned leaf descriptor plus the root handles needed to keep its trust chain live."""

    fd: int
    created: bool
    _revalidate: Callable[[], None]
    _close_roots: Callable[[], None]
    _closed: bool = False

    def revalidate(self) -> None:
        if self._closed:
            raise ValueError("control file lease is already closed")
        self._revalidate()

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            os.close(self.fd)
        finally:
            self._close_roots()


def _identity_from_stat(value: os.stat_result) -> tuple[int, int]:
    return int(value.st_dev), int(value.st_ino)


def _posix_open_directory_chain(
    skills_home: Path,
    *,
    expected_home_identity: tuple[int, int] | None = None,
) -> tuple[list[int], tuple[tuple[int, int], ...]]:
    """Open every POSIX root component directory-relative with O_NOFOLLOW."""

    nofollow = getattr(os, "O_NOFOLLOW", 0)
    directory = getattr(os, "O_DIRECTORY", 0)
    required_dir_fd = (os.open, os.stat, os.unlink)
    if (
        not nofollow
        or not directory
        or any(function not in os.supports_dir_fd for function in required_dir_fd)
    ):
        raise RuntimeError("safe POSIX directory-relative no-follow open is unavailable")
    home = Path(os.path.abspath(os.fspath(skills_home)))
    if not home.is_absolute() or not home.anchor:
        raise ValueError("skills home must be absolute")
    flags = os.O_RDONLY | nofollow | directory | getattr(os, "O_CLOEXEC", 0)
    descriptors: list[int] = []
    identities: list[tuple[int, int]] = []
    try:
        root_fd = os.open(home.anchor, flags)
        descriptors.append(root_fd)
        root_stat = os.fstat(root_fd)
        if not stat.S_ISDIR(root_stat.st_mode):
            raise ValueError("skills home anchor is not a directory")
        identities.append(_identity_from_stat(root_stat))
        for component in home.parts[1:]:
            parent_fd = descriptors[-1]
            child_fd = os.open(component, flags, dir_fd=parent_fd)
            descriptors.append(child_fd)
            child_stat = os.fstat(child_fd)
            entry_stat = os.stat(component, dir_fd=parent_fd, follow_symlinks=False)
            if (
                not stat.S_ISDIR(child_stat.st_mode)
                or stat.S_ISLNK(entry_stat.st_mode)
                or _identity_from_stat(child_stat) != _identity_from_stat(entry_stat)
            ):
                raise ValueError(f"skills home component identity/reparse mismatch: {component}")
            identities.append(_identity_from_stat(child_stat))
        if expected_home_identity is not None and identities[-1] != expected_home_identity:
            raise ValueError("trusted skills root changed after control-file preflight")
        return descriptors, tuple(identities)
    except Exception:
        for descriptor in reversed(descriptors):
            os.close(descriptor)
        raise


def _posix_revalidate_directory_chain(skills_home: Path, expected: tuple[tuple[int, int], ...]) -> None:
    descriptors, current = _posix_open_directory_chain(skills_home)
    try:
        if current != expected:
            raise ValueError("trusted skills root/parent identity changed")
    finally:
        for descriptor in reversed(descriptors):
            os.close(descriptor)


def _posix_open_verified_control_file(
    skills_home: Path,
    requested_name: str,
    *,
    write: bool,
    expected_home_identity: tuple[int, int],
) -> _ControlFileLease | None:
    descriptors, root_identities = _posix_open_directory_chain(
        skills_home, expected_home_identity=expected_home_identity
    )
    home_fd = descriptors[-1]
    leaf_fd: int | None = None
    created = False
    nofollow = os.O_NOFOLLOW
    base_flags = nofollow | getattr(os, "O_CLOEXEC", 0)
    try:
        _posix_revalidate_directory_chain(skills_home, root_identities)
        if write:
            try:
                leaf_fd = os.open(
                    requested_name,
                    os.O_RDWR | base_flags | os.O_CREAT | os.O_EXCL,
                    0o600,
                    dir_fd=home_fd,
                )
                created = True
            except FileExistsError:
                leaf_fd = os.open(requested_name, os.O_RDWR | base_flags, dir_fd=home_fd)
        else:
            try:
                leaf_fd = os.open(requested_name, os.O_RDONLY | base_flags, dir_fd=home_fd)
            except FileNotFoundError:
                for descriptor in reversed(descriptors):
                    os.close(descriptor)
                return None

        leaf_stat = os.fstat(leaf_fd)
        entry_stat = os.stat(requested_name, dir_fd=home_fd, follow_symlinks=False)
        leaf_identity = _identity_from_stat(leaf_stat)
        if (
            not stat.S_ISREG(leaf_stat.st_mode)
            or stat.S_ISLNK(entry_stat.st_mode)
            or leaf_identity != _identity_from_stat(entry_stat)
            or int(leaf_stat.st_nlink) != 1
        ):
            raise ValueError("control file leaf identity/reparse/link-count check failed")
        _posix_revalidate_directory_chain(skills_home, root_identities)

        def revalidate() -> None:
            current_leaf = os.fstat(leaf_fd)
            current_entry = os.stat(requested_name, dir_fd=home_fd, follow_symlinks=False)
            if (
                not stat.S_ISREG(current_leaf.st_mode)
                or stat.S_ISLNK(current_entry.st_mode)
                or _identity_from_stat(current_leaf) != leaf_identity
                or _identity_from_stat(current_entry) != leaf_identity
                or int(current_leaf.st_nlink) != 1
            ):
                raise ValueError("control file leaf changed after verified open")
            _posix_revalidate_directory_chain(skills_home, root_identities)

        def close_roots() -> None:
            for descriptor in reversed(descriptors):
                os.close(descriptor)

        return _ControlFileLease(leaf_fd, created, revalidate, close_roots)
    except Exception:
        if leaf_fd is not None:
            if created:
                try:
                    opened = os.fstat(leaf_fd)
                    current = os.stat(requested_name, dir_fd=home_fd, follow_symlinks=False)
                    if _identity_from_stat(opened) == _identity_from_stat(current):
                        os.unlink(requested_name, dir_fd=home_fd)
                except OSError:
                    pass
            os.close(leaf_fd)
        for descriptor in reversed(descriptors):
            os.close(descriptor)
        raise


@dataclass(frozen=True)
class _WindowsHandleSnapshot:
    attributes: int
    volume_serial: int
    file_id: int
    link_count: int
    final_path: str

    @property
    def identity(self) -> tuple[int, int]:
        return self.volume_serial, self.file_id


_WINDOWS_API_CACHE: dict[str, object] | None = None


def _windows_file_api() -> dict[str, object]:
    """Load pointer-sized Win32/NT file APIs with explicit ctypes prototypes."""

    global _WINDOWS_API_CACHE
    if _WINDOWS_API_CACHE is not None:
        return _WINDOWS_API_CACHE
    if os.name != "nt":
        raise RuntimeError("Win32 file API requested on a non-Windows host")
    from ctypes import wintypes

    class ByHandleFileInformation(ctypes.Structure):
        _fields_ = [
            ("dwFileAttributes", wintypes.DWORD),
            ("ftCreationTime", wintypes.FILETIME),
            ("ftLastAccessTime", wintypes.FILETIME),
            ("ftLastWriteTime", wintypes.FILETIME),
            ("dwVolumeSerialNumber", wintypes.DWORD),
            ("nFileSizeHigh", wintypes.DWORD),
            ("nFileSizeLow", wintypes.DWORD),
            ("nNumberOfLinks", wintypes.DWORD),
            ("nFileIndexHigh", wintypes.DWORD),
            ("nFileIndexLow", wintypes.DWORD),
        ]

    class FileDispositionInfo(ctypes.Structure):
        _fields_ = [("DeleteFile", wintypes.BOOLEAN)]

    class UnicodeString(ctypes.Structure):
        _fields_ = [
            ("Length", wintypes.USHORT),
            ("MaximumLength", wintypes.USHORT),
            ("Buffer", wintypes.LPWSTR),
        ]

    class IoStatusUnion(ctypes.Union):
        _fields_ = [("Status", wintypes.LONG), ("Pointer", ctypes.c_void_p)]

    class IoStatusBlock(ctypes.Structure):
        _anonymous_ = ("result",)
        _fields_ = [("result", IoStatusUnion), ("Information", ctypes.c_size_t)]

    class ObjectAttributes(ctypes.Structure):
        _fields_ = [
            ("Length", wintypes.ULONG),
            ("RootDirectory", wintypes.HANDLE),
            ("ObjectName", ctypes.POINTER(UnicodeString)),
            ("Attributes", wintypes.ULONG),
            ("SecurityDescriptor", ctypes.c_void_p),
            ("SecurityQualityOfService", ctypes.c_void_p),
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    create_file = kernel32.CreateFileW
    create_file.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.c_void_p,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    create_file.restype = wintypes.HANDLE
    get_information = kernel32.GetFileInformationByHandle
    get_information.argtypes = [wintypes.HANDLE, ctypes.POINTER(ByHandleFileInformation)]
    get_information.restype = wintypes.BOOL
    get_final_path = kernel32.GetFinalPathNameByHandleW
    get_final_path.argtypes = [wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD]
    get_final_path.restype = wintypes.DWORD
    close_handle = kernel32.CloseHandle
    close_handle.argtypes = [wintypes.HANDLE]
    close_handle.restype = wintypes.BOOL
    set_information = kernel32.SetFileInformationByHandle
    set_information.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    set_information.restype = wintypes.BOOL
    get_current_process = kernel32.GetCurrentProcess
    get_current_process.argtypes = []
    get_current_process.restype = wintypes.HANDLE
    get_process_handle_count = kernel32.GetProcessHandleCount
    get_process_handle_count.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    get_process_handle_count.restype = wintypes.BOOL
    ntdll = ctypes.WinDLL("ntdll", use_last_error=True)
    nt_create_file = ntdll.NtCreateFile
    nt_create_file.argtypes = [
        ctypes.POINTER(wintypes.HANDLE),
        wintypes.DWORD,
        ctypes.POINTER(ObjectAttributes),
        ctypes.POINTER(IoStatusBlock),
        ctypes.c_void_p,
        wintypes.ULONG,
        wintypes.ULONG,
        wintypes.ULONG,
        wintypes.ULONG,
        ctypes.c_void_p,
        wintypes.ULONG,
    ]
    nt_create_file.restype = wintypes.LONG
    rtl_nt_status_to_dos_error = ntdll.RtlNtStatusToDosError
    rtl_nt_status_to_dos_error.argtypes = [wintypes.LONG]
    rtl_nt_status_to_dos_error.restype = wintypes.ULONG
    _WINDOWS_API_CACHE = {
        "HANDLE": wintypes.HANDLE,
        "NTSTATUS": wintypes.LONG,
        "UNICODE_STRING": UnicodeString,
        "IO_STATUS_BLOCK": IoStatusBlock,
        "OBJECT_ATTRIBUTES": ObjectAttributes,
        "ByHandleFileInformation": ByHandleFileInformation,
        "FileDispositionInfo": FileDispositionInfo,
        "CreateFileW": create_file,
        "GetFileInformationByHandle": get_information,
        "GetFinalPathNameByHandleW": get_final_path,
        "CloseHandle": close_handle,
        "SetFileInformationByHandle": set_information,
        "GetCurrentProcess": get_current_process,
        "GetProcessHandleCount": get_process_handle_count,
        "NtCreateFile": nt_create_file,
        "RtlNtStatusToDosError": rtl_nt_status_to_dos_error,
    }
    return _WINDOWS_API_CACHE


def _windows_handle_value(handle: object) -> int:
    value = ctypes.cast(handle, ctypes.c_void_p).value if not isinstance(handle, int) else handle
    if value is None:
        return 0
    return int(value)


def _windows_close_handle(handle: int) -> None:
    api = _windows_file_api()
    api["CloseHandle"](api["HANDLE"](handle))


def _windows_process_handle_count() -> int:
    api = _windows_file_api()
    count = ctypes.c_ulong()
    if not api["GetProcessHandleCount"](api["GetCurrentProcess"](), ctypes.byref(count)):
        raise ctypes.WinError(ctypes.get_last_error())
    return int(count.value)


def _windows_create_file(
    path: Path,
    *,
    access: int,
    share: int,
    disposition: int,
    flags: int,
) -> tuple[int | None, int]:
    api = _windows_file_api()
    ctypes.set_last_error(0)
    raw = api["CreateFileW"](
        str(path),
        access,
        share,
        None,
        disposition,
        flags,
        None,
    )
    value = _windows_handle_value(raw)
    if value == ctypes.c_void_p(-1).value:
        return None, ctypes.get_last_error()
    return value, 0


def _windows_nt_create_relative(
    parent_handle: int,
    requested_name: str,
    *,
    access: int,
    disposition: int,
    share: int,
) -> tuple[int | None, int, int, int]:
    """Open one filename relative to a pinned directory handle, never a pathname.

    Return ``(handle, winerror, unsigned_ntstatus, io_information)``.  The
    OBJECT_ATTRIBUTES root is the already-verified parent handle and ObjectName
    is a filename-only UNICODE_STRING.  There is deliberately no path fallback.
    """

    require_valid_blacklist_name(requested_name)
    if any(separator in requested_name for separator in ("/", "\\")):
        raise ValueError("relative NT control-file object name must be filename-only")
    name_bytes = requested_name.encode("utf-16-le")
    if not name_bytes or len(name_bytes) > 0xFFFC:
        raise ValueError("relative NT control-file object name is invalid")

    api = _windows_file_api()
    name_buffer = ctypes.create_unicode_buffer(requested_name)
    object_name = api["UNICODE_STRING"]()
    object_name.Length = len(name_bytes)
    object_name.MaximumLength = len(name_bytes) + 2
    object_name.Buffer = ctypes.cast(name_buffer, ctypes.c_wchar_p)
    object_attributes = api["OBJECT_ATTRIBUTES"]()
    object_attributes.Length = ctypes.sizeof(object_attributes)
    object_attributes.RootDirectory = api["HANDLE"](parent_handle)
    object_attributes.ObjectName = ctypes.pointer(object_name)
    object_attributes.Attributes = _WINDOWS_OBJ_CASE_INSENSITIVE | _WINDOWS_OBJ_DONT_REPARSE
    object_attributes.SecurityDescriptor = None
    object_attributes.SecurityQualityOfService = None
    io_status = api["IO_STATUS_BLOCK"]()
    raw_handle = api["HANDLE"]()
    create_options = (
        _WINDOWS_FILE_OPEN_REPARSE_POINT
        | _WINDOWS_FILE_SYNCHRONOUS_IO_NONALERT
        | _WINDOWS_FILE_NON_DIRECTORY_FILE
    )
    status = int(
        api["NtCreateFile"](
            ctypes.byref(raw_handle),
            access,
            ctypes.byref(object_attributes),
            ctypes.byref(io_status),
            None,
            0x80,
            share,
            disposition,
            create_options,
            None,
            0,
        )
    )
    unsigned_status = ctypes.c_uint32(status).value
    value = _windows_handle_value(raw_handle)
    if status < 0:
        if value and value != ctypes.c_void_p(-1).value:
            _windows_close_handle(value)
        winerror = int(api["RtlNtStatusToDosError"](api["NTSTATUS"](status)))
        return None, winerror, unsigned_status, int(io_status.Information)
    if not value or value == ctypes.c_void_p(-1).value:
        raise OSError("NtCreateFile succeeded without returning a valid handle")
    return value, 0, unsigned_status, int(io_status.Information)


def _normalize_windows_final_path(value: str) -> str:
    if value.startswith("\\\\?\\UNC\\"):
        value = "\\\\" + value[8:]
    elif value.startswith("\\\\?\\"):
        value = value[4:]
    return ntpath.normcase(ntpath.normpath(value))


def _windows_handle_snapshot(handle: int) -> _WindowsHandleSnapshot:
    api = _windows_file_api()
    info = api["ByHandleFileInformation"]()
    if not api["GetFileInformationByHandle"](api["HANDLE"](handle), ctypes.byref(info)):
        raise ctypes.WinError(ctypes.get_last_error())
    needed = api["GetFinalPathNameByHandleW"](api["HANDLE"](handle), None, 0, 0)
    if not needed:
        raise ctypes.WinError(ctypes.get_last_error())
    buffer = ctypes.create_unicode_buffer(needed + 1)
    written = api["GetFinalPathNameByHandleW"](api["HANDLE"](handle), buffer, len(buffer), 0)
    if not written or written >= len(buffer):
        raise ctypes.WinError(ctypes.get_last_error())
    file_id = (int(info.nFileIndexHigh) << 32) | int(info.nFileIndexLow)
    return _WindowsHandleSnapshot(
        attributes=int(info.dwFileAttributes),
        volume_serial=int(info.dwVolumeSerialNumber),
        file_id=file_id,
        link_count=int(info.nNumberOfLinks),
        final_path=_normalize_windows_final_path(buffer.value),
    )


def _windows_directory_paths(skills_home: Path) -> tuple[Path, ...]:
    home = Path(ntpath.abspath(str(skills_home)))
    if not home.is_absolute() or not home.anchor:
        raise ValueError("skills home must be absolute")
    current = Path(home.anchor)
    paths = [current]
    for component in home.parts[1:]:
        current = current / component
        paths.append(current)
    return tuple(paths)


def _windows_open_directory_chain(
    skills_home: Path,
    *,
    expected_home_identity: tuple[int, int] | None = None,
) -> tuple[list[int], tuple[_WindowsHandleSnapshot, ...], tuple[Path, ...]]:
    file_traverse, file_read_attributes = 0x0020, 0x0080
    file_share_read, file_share_write = 0x1, 0x2
    open_existing = 3
    file_attribute_directory, file_attribute_reparse_point = 0x10, 0x400
    paths = _windows_directory_paths(skills_home)
    handles: list[int] = []
    snapshots: list[_WindowsHandleSnapshot] = []
    try:
        for path in paths:
            handle, error = _windows_create_file(
                path,
                access=file_traverse | file_read_attributes,
                share=file_share_read | file_share_write,
                disposition=open_existing,
                flags=_WINDOWS_FILE_FLAG_BACKUP_SEMANTICS | _WINDOWS_FILE_FLAG_OPEN_REPARSE_POINT,
            )
            if handle is None:
                raise OSError(error, f"safe Windows directory open failed: {path}")
            handles.append(handle)
            snapshot = _windows_handle_snapshot(handle)
            expected_path = _normalize_windows_final_path(str(path))
            if (
                not snapshot.attributes & file_attribute_directory
                or snapshot.attributes & file_attribute_reparse_point
                or snapshot.final_path != expected_path
            ):
                raise ValueError(f"skills home root/parent reparse or final-path mismatch: {path}")
            snapshots.append(snapshot)
        if expected_home_identity is not None and snapshots[-1].file_id != expected_home_identity[1]:
            raise ValueError("trusted skills root changed after control-file preflight")
        return handles, tuple(snapshots), paths
    except Exception:
        for handle in reversed(handles):
            _windows_close_handle(handle)
        raise


def _windows_revalidate_directory_chain(
    handles: list[int],
    expected: tuple[_WindowsHandleSnapshot, ...],
    paths: tuple[Path, ...],
) -> None:
    file_attribute_directory, file_attribute_reparse_point = 0x10, 0x400
    if len(handles) != len(expected) or len(handles) != len(paths):
        raise ValueError("trusted skills root handle chain is incomplete")
    for handle, snapshot, path in zip(handles, expected, paths, strict=True):
        current = _windows_handle_snapshot(handle)
        if (
            current.identity != snapshot.identity
            or current.final_path != snapshot.final_path
            or current.final_path != _normalize_windows_final_path(str(path))
            or not current.attributes & file_attribute_directory
            or current.attributes & file_attribute_reparse_point
        ):
            raise ValueError("trusted skills root/parent identity or final path changed")


def _windows_mark_delete_on_close(handle: int) -> None:
    api = _windows_file_api()
    disposition = api["FileDispositionInfo"](True)
    ctypes.set_last_error(0)
    if not api["SetFileInformationByHandle"](
        api["HANDLE"](handle),
        4,
        ctypes.byref(disposition),
        ctypes.sizeof(disposition),
    ):
        raise ctypes.WinError(ctypes.get_last_error())


def _windows_open_verified_control_file(
    skills_home: Path,
    requested_name: str,
    *,
    write: bool,
    expected_home_identity: tuple[int, int],
) -> _ControlFileLease | None:
    import msvcrt

    file_read_data, file_write_data = 0x0001, 0x0002
    file_read_attributes, delete, synchronize = 0x0080, 0x00010000, 0x00100000
    file_share_read, file_share_write = 0x1, 0x2
    file_attribute_directory, file_attribute_reparse_point = 0x10, 0x400
    handles, root_snapshots, root_paths = _windows_open_directory_chain(
        skills_home, expected_home_identity=expected_home_identity
    )
    raw_leaf: int | None = None
    created = False
    leaf_fd: int | None = None
    try:
        _windows_revalidate_directory_chain(handles, root_snapshots, root_paths)
        parent_handle = handles[-1]
        expected_leaf_path = _normalize_windows_final_path(
            ntpath.join(root_snapshots[-1].final_path, requested_name)
        )
        read_access = file_read_data | file_read_attributes | synchronize
        write_access = read_access | file_write_data
        share = file_share_read | file_share_write
        if write:
            raw_leaf, error, status, information = _windows_nt_create_relative(
                parent_handle,
                access=write_access | delete,
                requested_name=requested_name,
                disposition=_WINDOWS_FILE_CREATE,
                share=share,
            )
            if raw_leaf is None and status == _WINDOWS_STATUS_OBJECT_NAME_COLLISION:
                raw_leaf, error, status, information = _windows_nt_create_relative(
                    parent_handle,
                    requested_name=requested_name,
                    access=write_access,
                    disposition=_WINDOWS_FILE_OPEN,
                    share=share,
                )
            else:
                created = raw_leaf is not None
            if raw_leaf is None:
                raise OSError(error, f"safe relative Windows control-file open failed: {requested_name}")
            if created and information != _WINDOWS_FILE_CREATED:
                raise ValueError("relative Windows control-file create returned unexpected disposition")
            if not created and information != _WINDOWS_FILE_OPENED:
                raise ValueError("relative Windows control-file open returned unexpected disposition")
        else:
            raw_leaf, error, status, information = _windows_nt_create_relative(
                parent_handle,
                requested_name=requested_name,
                access=read_access,
                disposition=_WINDOWS_FILE_OPEN,
                share=share,
            )
            if raw_leaf is None and status in {
                _WINDOWS_STATUS_OBJECT_NAME_NOT_FOUND,
                _WINDOWS_STATUS_OBJECT_PATH_NOT_FOUND,
            }:
                for handle in reversed(handles):
                    _windows_close_handle(handle)
                return None
            if raw_leaf is None:
                raise OSError(error, f"safe relative Windows control-file open failed: {requested_name}")
            if information != _WINDOWS_FILE_OPENED:
                raise ValueError("relative Windows control-file read-open returned unexpected disposition")

        leaf_snapshot = _windows_handle_snapshot(raw_leaf)
        if (
            leaf_snapshot.attributes & (file_attribute_directory | file_attribute_reparse_point)
            or leaf_snapshot.final_path != expected_leaf_path
            or ntpath.dirname(leaf_snapshot.final_path) != root_snapshots[-1].final_path
            or leaf_snapshot.link_count != 1
        ):
            raise ValueError("control file leaf reparse, hardlink, or final-path mismatch")
        _windows_revalidate_directory_chain(handles, root_snapshots, root_paths)
        descriptor_flags = (
            (os.O_RDWR if write else os.O_RDONLY)
            | getattr(os, "O_BINARY", 0)
            | getattr(os, "O_NOINHERIT", 0)
        )
        leaf_fd = msvcrt.open_osfhandle(raw_leaf, descriptor_flags)
        raw_leaf = None

        def revalidate() -> None:
            current_handle = int(msvcrt.get_osfhandle(leaf_fd))
            current = _windows_handle_snapshot(current_handle)
            if (
                current.identity != leaf_snapshot.identity
                or current.final_path != leaf_snapshot.final_path
                or current.attributes & (file_attribute_directory | file_attribute_reparse_point)
                or current.link_count != 1
            ):
                raise ValueError("control file leaf identity/final path changed")
            _windows_revalidate_directory_chain(handles, root_snapshots, root_paths)

        def close_roots() -> None:
            for handle in reversed(handles):
                _windows_close_handle(handle)

        return _ControlFileLease(leaf_fd, created, revalidate, close_roots)
    except Exception as operation_error:
        cleanup_errors: list[Exception] = []
        if leaf_fd is not None:
            try:
                if created:
                    _windows_mark_delete_on_close(int(msvcrt.get_osfhandle(leaf_fd)))
            except Exception as error:
                cleanup_errors.append(error)
            finally:
                try:
                    os.close(leaf_fd)
                except Exception as error:
                    cleanup_errors.append(error)
        if raw_leaf is not None:
            try:
                if created:
                    _windows_mark_delete_on_close(raw_leaf)
            except Exception as error:
                cleanup_errors.append(error)
            finally:
                try:
                    _windows_close_handle(raw_leaf)
                except Exception as error:
                    cleanup_errors.append(error)
        for handle in reversed(handles):
            try:
                _windows_close_handle(handle)
            except Exception as error:
                cleanup_errors.append(error)
        if cleanup_errors:
            raise RuntimeError(
                "Windows control-file rejection cleanup failed after all closure paths ran: "
                + "; ".join(str(error) for error in cleanup_errors)
            ) from operation_error
        raise


def _open_verified_control_file(
    skills_home: Path,
    requested_name: str,
    *,
    write: bool,
) -> _ControlFileLease | None:
    """Open one control leaf relative to a pinned, no-follow root chain."""

    admitted_home, preflight_home_identity = _admit_skills_home(skills_home, create=False)
    _admit_control_file(admitted_home, requested_name, "control file")
    if os.name == "nt":
        return _windows_open_verified_control_file(
            admitted_home,
            requested_name,
            write=write,
            expected_home_identity=preflight_home_identity,
        )
    return _posix_open_verified_control_file(
        admitted_home,
        requested_name,
        write=write,
        expected_home_identity=preflight_home_identity,
    )

def _transactional_install(src: Path, dst: Path) -> None:
    """Stage, validate, and atomically promote only inside the trusted skills root."""
    _tree_inventory(src)
    expected_hash = _tree_hash(src)
    skills_home, home_identity = _admit_skills_home(dst.parent, create=True)
    dst = _assert_descendant(dst, skills_home, "destination")
    if dst.parent != skills_home or (dst.exists() and _is_link_or_reparse(dst)):
        raise ValueError(f"destination is not a direct skill child: {dst}")

    control = skills_home / ".skill-arbiter-install-control"
    control_created = False
    if not control.exists():
        _recheck_directory(skills_home, home_identity, "trusted skills root")
        control.mkdir(mode=0o700)
        control_created = True
    _assert_descendant(control, skills_home, "operation control directory")
    if not control.is_dir() or _is_link_or_reparse(control):
        raise ValueError("operation control directory is not direct")
    control_identity = _path_identity(control)
    stage_root = Path(tempfile.mkdtemp(prefix=f".{dst.name}.operation-", dir=control))
    stage_identity = _path_identity(stage_root)
    staged = stage_root / "staged"
    backup = stage_root / "rollback"
    backup_created = False
    backup_identity: tuple[int, int] | None = None
    promoted = False
    try:
        shutil.copytree(src, staged, symlinks=True)
        _validate_staged_skill(staged, expected_hash)
        _recheck_directory(skills_home, home_identity, "trusted skills root")
        _recheck_directory(control, control_identity, "operation control directory")
        _recheck_directory(stage_root, stage_identity, "operation staging directory")
        if dst.exists():
            if _is_link_or_reparse(dst):
                raise ValueError(f"destination swapped to link/reparse: {dst}")
            os.replace(dst, backup)
            backup_created = True
            backup_identity = _path_identity(backup)
        _recheck_directory(skills_home, home_identity, "trusted skills root")
        _recheck_directory(control, control_identity, "operation control directory")
        _recheck_directory(stage_root, stage_identity, "operation staging directory")
        try:
            os.replace(staged, dst)
            promoted = True
        except Exception:
            raise
        if backup_created:
            assert backup_identity is not None
            _safe_rmtree(backup, stage_root, backup_identity, "rollback cleanup")
            backup_created = False
    finally:
        # Restore precedes all cleanup: a post-backup recheck must never delete known-good data.
        if not promoted and backup_created:
            assert backup_identity is not None
            _recheck_directory(skills_home, home_identity, "trusted skills root")
            _recheck_directory(control, control_identity, "operation control directory")
            _recheck_directory(stage_root, stage_identity, "operation staging directory")
            if not backup.is_dir() or _is_link_or_reparse(backup) or _path_identity(backup) != backup_identity:
                raise ValueError("rollback missing, swapped, or reparse after failed promotion")
            if dst.exists():
                raise ValueError("destination unexpectedly exists before rollback restore")
            os.replace(backup, dst)
            backup_created = False
        if backup_created:
            raise ValueError("rollback remains un-restored; refusing staging cleanup")
        if stage_root.exists():
            _recheck_directory(control, control_identity, "operation control directory")
            _safe_rmtree(stage_root, control, stage_identity, "operation staging cleanup")
        if control_created and control.exists():
            _recheck_directory(skills_home, home_identity, "trusted skills root")
            _recheck_directory(control, control_identity, "operation control directory")
            control.rmdir()


def install_curated_skill(repo_root: Path, skills_home: Path, skill: str, dry_run: bool) -> None:
    """Install one curated skill into the destination skills directory."""

    require_valid_skill_name(skill)
    src = repo_root / CURATED_PATH / skill
    if not src.is_dir():
        raise FileNotFoundError(f"Curated skill not found: {src}")
    dst = skills_home / skill
    if dry_run:
        return
    _transactional_install(src, dst)


def install_local_skill(source_dir: Path, skills_home: Path, skill: str, dry_run: bool) -> None:
    """Install one local skill from a provided source directory."""

    require_valid_skill_name(skill)
    source_path = source_dir / skill
    if source_path.is_symlink():
        raise ValueError(f"Local skill path cannot be a symlink: {source_path}")
    src = source_path.resolve()
    if not src.is_dir():
        raise FileNotFoundError(f"Local skill not found: {src}")
    dst = skills_home / skill
    if dry_run:
        return
    # Keep in place when source and destination are identical.
    if src == dst:
        return
    _transactional_install(src, dst)


def ensure_approved_skill_installed(
    *,
    source_dir: Path | None,
    repo_root: Path | None,
    skills_home: Path,
    skill: str,
    dry_run: bool,
    refresh_existing: bool = False,
) -> str:
    """Ensure an approved skill matches the current approved source."""

    require_valid_skill_name(skill)
    dst = skills_home / skill
    existed_before = dst.is_dir()
    if existed_before and not refresh_existing:
        return "present"
    if source_dir is not None:
        install_local_skill(source_dir, skills_home, skill, dry_run)
    else:
        if repo_root is None:
            raise RuntimeError("Internal error: missing cloned repository")
        install_curated_skill(repo_root, skills_home, skill, dry_run)
    if dst.is_dir():
        return "synced" if existed_before and refresh_existing else "restored"
    return "present"


def resolve_source_skill_dir(*, source_dir: Path | None, repo_root: Path | None, skill: str) -> Path:
    """Resolve the candidate skill directory before installation."""

    require_valid_skill_name(skill)
    if source_dir is not None:
        source_path = source_dir / skill
        if source_path.is_symlink():
            raise ValueError(f"Local skill path cannot be a symlink: {source_path}")
        return source_path.resolve()
    if repo_root is None:
        raise RuntimeError("Internal error: missing cloned repository")
    return (repo_root / CURATED_PATH / skill).resolve()


def is_repo_owned_source_dir(source_dir: Path | None) -> bool:
    """Return True only for repo-local candidate roots, not arbitrary external source dirs."""

    if source_dir is None:
        return False
    try:
        resolved = source_dir.resolve()
        candidate_root = (Path.cwd() / "skill-candidates").resolve()
        resolved.relative_to(candidate_root)
        return True
    except (OSError, ValueError):
        return False


def remove_skill(skills_home: Path, skill: str, dry_run: bool) -> None:
    """Remove only a direct, identity-checked child of an admitted skills home."""

    require_valid_skill_name(skill)
    if dry_run:
        return
    home, identity = _admit_skills_home(skills_home, create=False)
    dst = _assert_descendant(home / skill, home, "remove target")
    if dst.exists():
        if _is_link_or_reparse(dst):
            raise ValueError(f"remove target cannot be link/reparse: {dst}")
        _recheck_directory(home, identity, "trusted skills root")
        _safe_rmtree(dst, home, _path_identity(dst), "remove target")


def write_blacklist(skills_home: Path, requested_name: str, names: set[str], dry_run: bool) -> None:
    """Write blacklist file content through the guarded control-file path."""

    write_name_file(skills_home, requested_name, names, dry_run)


def write_name_file(skills_home: Path, requested_name: str, names: set[str], dry_run: bool) -> None:
    """Write through the same verified no-follow control-file handle."""
    if dry_run:
        return
    lease = _open_verified_control_file(skills_home, requested_name, write=True)
    if lease is None:
        raise ValueError("control file disappeared during safe create")
    try:
        lease.revalidate()
        payload = "".join(f"{name}\n" for name in sorted(names)).encode("utf-8")
        os.lseek(lease.fd, 0, os.SEEK_SET)
        os.ftruncate(lease.fd, 0)
        remaining = memoryview(payload)
        while remaining:
            written = os.write(lease.fd, remaining)
            if written <= 0:
                raise OSError("control file write made no progress")
            remaining = remaining[written:]
    finally:
        lease.close()


def load_name_file(skills_home: Path, requested_name: str) -> set[str]:
    """Read through the same verified no-follow control-file handle."""
    lease = _open_verified_control_file(skills_home, requested_name, write=False)
    if lease is None:
        return set()
    try:
        lease.revalidate()
        os.lseek(lease.fd, 0, os.SEEK_SET)
        chunks = []
        while True:
            chunk = os.read(lease.fd, 65536)
            if not chunk:
                break
            chunks.append(chunk)
        return {line.strip() for line in b"".join(chunks).decode("utf-8").splitlines() if line.strip()}
    finally:
        lease.close()


def clone_repo(url: str) -> Path:
    """Clone skills repository and return the cloned repo path."""

    tmp_dir = Path(tempfile.mkdtemp(prefix="skill-arbiter-"))
    repo_root = tmp_dir / "repo"
    run(["git", "clone", "--depth", "1", url, str(repo_root)])
    return repo_root


def load_third_party_skill_names(source_dir: Path | None) -> set[str]:
    """Load attributed third-party skill names for a local candidate overlay."""

    if source_dir is None:
        return set()
    attribution_path = source_dir.parent / "references" / "third-party-skill-attribution.md"
    if not attribution_path.is_file():
        return set()
    names: set[str] = set()
    for line in attribution_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        match = THIRD_PARTY_SKILL_ROW_RE.match(line.strip())
        if match:
            names.add(match.group("skill").strip())
    return names


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments."""

    parser = argparse.ArgumentParser(description="Arbitrate curated skills for runaway rg.exe churn")
    parser.add_argument("skills", nargs="+", help="Curated skill names to test")
    parser.add_argument("--window", type=int, default=10, help="Sampling window in seconds")
    parser.add_argument(
        "--baseline-window",
        type=int,
        default=3,
        help="Baseline sampling window before each install (seconds)",
    )
    parser.add_argument("--threshold", type=int, default=3, help="Consecutive non-zero threshold")
    parser.add_argument(
        "--max-rg",
        type=int,
        default=MAX_ALLOWED_RG_LIMIT,
        help=(
            "Remove skill if any delta sample (raw - baseline_max) >= max-rg "
            f"(must be 1-{MAX_ALLOWED_RG_LIMIT})"
        ),
    )
    parser.add_argument("--json-out", default="", help="Optional path for machine-readable summary")
    parser.add_argument("--repo", default=DEFAULT_REPO, help="Git repository containing curated skills")
    parser.add_argument(
        "--source-dir",
        default="",
        help="Optional local skill source directory; when set, skips repo clone and installs <source-dir>/<skill>",
    )
    parser.add_argument("--dest", default=str(DEFAULT_SKILLS_HOME), help="Destination skills home")
    parser.add_argument("--blacklist", default=".blacklist.local", help="Blacklist filename under dest")
    parser.add_argument("--whitelist", default=".whitelist.local", help="Whitelist filename under dest")
    parser.add_argument(
        "--immutable",
        default=DEFAULT_IMMUTABLE_FILE,
        help="Immutable filename under dest; listed skills are never removed or blacklisted",
    )
    parser.add_argument("--dry-run", action="store_true", help="Report actions without modifying files")
    parser.add_argument(
        "--promote-safe",
        action="store_true",
        help="When a skill passes arbitration, add it to whitelist and immutable files",
    )
    parser.add_argument(
        "--personal-lockdown",
        action="store_true",
        help="Personal mode: require --source-dir, force promote-safe, and harden local control paths",
    )
    parser.add_argument(
        "--preserve-existing-rg",
        action="store_true",
        help=(
            "Do not terminate pre-existing rg.exe processes. Use baseline-normalized "
            "sampling only; preferred for attached Codex/IDE sessions."
        ),
    )
    return parser.parse_args()


def normalize_skills(raw_skills: list[str]) -> list[str]:
    """Normalize CLI skill list and reject empty entries."""

    skills: list[str] = []
    for skill in raw_skills:
        normalized = skill.strip()
        if not normalized:
            raise ValueError("Empty skill name is not allowed")
        require_valid_skill_name(normalized)
        skills.append(normalized)
    return skills


def main() -> int:
    """Run the arbitration workflow and print summary table."""

    args = parse_args()
    # Do not resolve --dest: resolving would follow a root/parent reparse before
    # the directory-relative/handle-bound admission layer can reject it.
    skills_home = Path(args.dest).expanduser().absolute()
    try:
        require_valid_blacklist_name(args.blacklist)
        require_valid_blacklist_name(args.whitelist)
        require_valid_blacklist_name(args.immutable)
        if args.personal_lockdown and not args.source_dir:
            raise ValueError("--personal-lockdown requires --source-dir")
        if args.blacklist == args.whitelist:
            raise ValueError("--blacklist and --whitelist must be different files")
        if args.immutable in {args.blacklist, args.whitelist}:
            raise ValueError("--immutable must be different from --blacklist/--whitelist")
        if args.max_rg < 1 or args.max_rg > MAX_ALLOWED_RG_LIMIT:
            raise ValueError(f"--max-rg must be between 1 and {MAX_ALLOWED_RG_LIMIT}")
        if args.threshold < 1:
            raise ValueError("--threshold must be >= 1")
        if args.window < 1:
            raise ValueError("--window must be >= 1")
        if args.baseline_window < 1:
            raise ValueError("--baseline-window must be >= 1")
        normalized_skills = normalize_skills(args.skills)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    # In personal mode, always pin passing local skills.
    if args.personal_lockdown:
        args.promote_safe = True

    try:
        blacklist = load_name_file(skills_home, args.blacklist)
        whitelist = load_name_file(skills_home, args.whitelist)
        immutable: set[str] = set()
        for name in load_name_file(skills_home, args.immutable):
            try:
                require_valid_skill_name(name)
            except ValueError:
                print(f"warning: ignored invalid immutable entry: {name!r}", file=sys.stderr)
                continue
            immutable.add(name)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"error: safe control-file read failed: {exc}", file=sys.stderr)
        return 2
    overlap = blacklist & whitelist
    if overlap:
        # Safety rail: conflicting entries should stay restricted by default.
        whitelist -= overlap
        print(
            f"warning: ignored {len(overlap)} whitelist entries that are blacklisted",
            file=sys.stderr,
        )
    immutable_blacklisted = immutable & blacklist
    if immutable_blacklisted:
        immutable -= immutable_blacklisted
        print(
            f"warning: ignored {len(immutable_blacklisted)} immutable entries that are blacklisted",
            file=sys.stderr,
        )
    results: list[ArbitrationResult] = []
    source_dir = Path(args.source_dir).expanduser().resolve() if args.source_dir else None
    if source_dir and not source_dir.is_dir():
        print(f"error: --source-dir does not exist: {source_dir}", file=sys.stderr)
        return 2
    third_party_skill_names = load_third_party_skill_names(source_dir)
    remaining_skills: list[str] = []
    for skill in normalized_skills:
        if skill in blacklist:
            remove_skill(skills_home, skill, args.dry_run)
            if not args.dry_run:
                maybe_kill_rg_windows(preserve_existing_rg=args.preserve_existing_rg)
            results.append(
                ArbitrationResult(
                    skill=skill,
                    installed=False,
                    samples=[],
                    max_rg=0,
                    persistent_nonzero=False,
                    action="deleted",
                    note="already blacklisted; permanently deleted",
                )
            )
            continue
        remaining_skills.append(skill)

    repo_root = clone_repo(args.repo) if remaining_skills and not source_dir else None
    try:
        for skill in remaining_skills:
            if skill in immutable:
                try:
                    install_state = ensure_approved_skill_installed(
                        source_dir=source_dir,
                        repo_root=repo_root,
                        skills_home=skills_home,
                        skill=skill,
                        dry_run=args.dry_run,
                        refresh_existing=True,
                    )
                except (FileNotFoundError, ValueError) as exc:
                    print(f"error: {exc}", file=sys.stderr)
                    return 2
                installed = (skills_home / skill).is_dir()
                note = "immutable locally; never removed/blacklisted"
                if install_state == "restored":
                    verb = "would restore" if args.dry_run else "restored"
                    note = f"immutable locally; {verb} missing install from approved source"
                elif install_state == "synced":
                    verb = "would sync" if args.dry_run else "synced"
                    note = f"immutable locally; {verb} existing install from approved source"
                results.append(
                    ArbitrationResult(
                        skill=skill,
                        installed=installed,
                        samples=[],
                        max_rg=0,
                        persistent_nonzero=False,
                        action="kept",
                        note=note,
                    )
                )
                continue
            # Local whitelist always wins: keep approved skills installed and skip arbitration.
            if skill in whitelist:
                try:
                    install_state = ensure_approved_skill_installed(
                        source_dir=source_dir,
                        repo_root=repo_root,
                        skills_home=skills_home,
                        skill=skill,
                        dry_run=args.dry_run,
                        refresh_existing=True,
                    )
                except (FileNotFoundError, ValueError) as exc:
                    print(f"error: {exc}", file=sys.stderr)
                    return 2
                note = "whitelisted locally; skipped arbitration"
                if install_state == "restored":
                    verb = "would restore" if args.dry_run else "restored"
                    note = f"whitelisted locally; {verb} missing install from approved source"
                elif install_state == "synced":
                    verb = "would sync" if args.dry_run else "synced"
                    note = f"whitelisted locally; {verb} existing install from approved source"
                if args.personal_lockdown:
                    immutable.add(skill)
                    note = "whitelisted locally; pinned immutable via personal-lockdown"
                    if install_state == "restored":
                        verb = "would restore" if args.dry_run else "restored"
                        note = (
                            f"whitelisted locally; {verb} missing install and pinned immutable "
                            "via personal-lockdown"
                        )
                    elif install_state == "synced":
                        verb = "would sync" if args.dry_run else "synced"
                        note = (
                            f"whitelisted locally; {verb} existing install and pinned immutable "
                            "via personal-lockdown"
                        )
                results.append(
                    ArbitrationResult(
                        skill=skill,
                        installed=(skills_home / skill).is_dir(),
                        samples=[],
                        max_rg=0,
                        persistent_nonzero=False,
                        action="kept",
                        note=note,
                    )
                )
                continue
            try:
                source_skill_dir = resolve_source_skill_dir(
                    source_dir=source_dir,
                    repo_root=repo_root,
                    skill=skill,
                )
                supply_chain_findings = scan_skill_dir_content(source_skill_dir)
                scan_root = source_dir if source_dir is not None else repo_root
                if scan_root is not None:
                    supply_chain_findings.extend(scan_skill_tree(source_skill_dir, scan_root))
                supply_chain_summary = summarize_findings(supply_chain_findings)
                supply_chain_codes = list(dict.fromkeys(supply_chain_summary["codes"]))
                is_repo_owned_candidate = bool(
                    source_dir is not None
                    and is_repo_owned_source_dir(source_dir)
                    and skill not in third_party_skill_names
                )
                if (
                    not is_repo_owned_candidate
                    and (
                        supply_chain_summary["blocker_count"] > 0
                        or supply_chain_summary["warning_count"] > 0
                    )
                ):
                    remove_skill(skills_home, skill, args.dry_run)
                    if not args.dry_run:
                        maybe_kill_rg_windows(preserve_existing_rg=args.preserve_existing_rg)
                    blacklist.add(skill)
                    whitelist.discard(skill)
                    results.append(
                        ArbitrationResult(
                            skill=skill,
                            installed=False,
                            samples=[],
                            max_rg=0,
                            persistent_nonzero=False,
                            action="deleted",
                            note=(
                                "blocked by supply-chain guard: "
                                f"{','.join(supply_chain_codes) or 'unspecified'}"
                            ),
                            supply_chain_blocked=True,
                            supply_chain_codes=supply_chain_codes,
                        )
                    )
                    continue
                if not args.dry_run:
                    maybe_kill_rg_windows(preserve_existing_rg=args.preserve_existing_rg)
                baseline_samples = sample_counter(args.baseline_window)
                baseline_max = max(baseline_samples) if baseline_samples else 0
                if source_dir:
                    install_local_skill(source_dir, skills_home, skill, args.dry_run)
                else:
                    if repo_root is None:
                        raise RuntimeError("Internal error: missing cloned repository")
                    install_curated_skill(repo_root, skills_home, skill, args.dry_run)
            except (FileNotFoundError, ValueError) as exc:
                print(f"error: {exc}", file=sys.stderr)
                return 2
            raw_samples = sample_counter(args.window)
            samples = normalize_samples(raw_samples, baseline_max)
            max_rg = max(samples) if samples else 0
            raw_max_rg = max(raw_samples) if raw_samples else 0
            persistent = has_persistent_nonzero(samples, max(args.threshold, 1))
            raw_persistent = has_persistent_nonzero(raw_samples, max(args.threshold, 1))
            should_remove = persistent or (max_rg >= args.max_rg)
            sample_note = f"baseline_max={baseline_max};raw_max={raw_max_rg};delta_max={max_rg}"
            if should_remove:
                if skill in immutable:
                    action = "kept"
                    note = f"immutable locally; removal skipped ({sample_note})"
                else:
                    remove_skill(skills_home, skill, args.dry_run)
                    if not args.dry_run:
                        maybe_kill_rg_windows(preserve_existing_rg=args.preserve_existing_rg)
                    blacklist.add(skill)
                    whitelist.discard(skill)
                    action = "deleted"
                    note = f"blacklisted due to rg churn; permanently deleted ({sample_note})"
            else:
                action = "kept"
                note = f"delta within guardrail ({sample_note})"
                if args.promote_safe:
                    whitelist.add(skill)
                    immutable.add(skill)
                    note = f"promoted to whitelist+immutable ({sample_note})"
                    if args.personal_lockdown:
                        note = f"promoted to whitelist+immutable (personal-lockdown) ({sample_note})"
                    if supply_chain_codes and is_repo_owned_candidate:
                        note = (
                            "promoted to whitelist+immutable (personal-lockdown; repo-owned "
                            f"supply-chain codes={','.join(supply_chain_codes)}) ({sample_note})"
                        )
                elif source_dir is None:
                    # Third-party candidates are deny-by-default unless explicitly promoted.
                    remove_skill(skills_home, skill, args.dry_run)
                    action = "deleted"
                    note = f"passed arbitration but not promoted; third-party default deny ({sample_note})"
            results.append(
                ArbitrationResult(
                    skill=skill,
                    installed=True,
                    samples=samples,
                    max_rg=max_rg,
                    persistent_nonzero=persistent,
                    action=action,
                    note=note,
                    baseline_samples=baseline_samples,
                    raw_samples=raw_samples,
                    baseline_max=baseline_max,
                    raw_max_rg=raw_max_rg,
                    raw_persistent_nonzero=raw_persistent,
                    supply_chain_codes=supply_chain_codes,
                )
            )
    finally:
        if repo_root is not None:
            shutil.rmtree(repo_root.parent, ignore_errors=True)

    try:
        write_name_file(skills_home, args.blacklist, blacklist, args.dry_run)
        write_name_file(skills_home, args.whitelist, whitelist, args.dry_run)
        write_name_file(skills_home, args.immutable, immutable, args.dry_run)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"error: safe control-file write failed: {exc}", file=sys.stderr)
        return 2

    payload = {
        "maintainer_alias": "grtninja",
        "license": "MIT",
        "skill": "skill-arbiter",
        "sampling_mode": "baseline-normalized-delta",
        "baseline_window": int(args.baseline_window),
        "dry_run": bool(args.dry_run),
        "preserve_existing_rg": bool(args.preserve_existing_rg),
        "results": [asdict(row) for row in results],
        "blacklist": sorted(blacklist),
        "whitelist": sorted(whitelist),
        "immutable": sorted(immutable),
    }
    if args.json_out:
        Path(args.json_out).expanduser().write_text(
            json.dumps(payload, indent=2, ensure_ascii=True),
            encoding="utf-8",
        )

    print("skill,installed,max_rg,persistent_nonzero,action,note")
    for row in results:
        print(
            f"{row.skill},{str(row.installed).lower()},{row.max_rg},"
            f"{str(row.persistent_nonzero).lower()},{row.action},{row.note}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
