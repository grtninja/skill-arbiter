"""Windows credential username validation and existing-record metadata repair.

Never authenticates to a server, invokes a secret broker, or dereferences a
credential blob. Real writes preserve the OS-owned blob for one exact target/type.
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import ipaddress
import json
import os
import re
import socket
import unicodedata
from collections.abc import Callable
from ctypes import wintypes
from dataclasses import dataclass


class AdapterError(Exception):
    def __init__(self, code: str, native_code: int | None = None):
        super().__init__(code)
        self.code = code
        self.native_code = native_code


def normalize_host(value: str) -> str:
    if not value or value != value.strip():
        raise AdapterError("invalid_host")
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        pass
    host = value.rstrip(".").casefold()
    # Windows/NetBIOS hostnames may contain underscores.
    if len(host) > 255 or not re.fullmatch(
        r"[a-z0-9_](?:[a-z0-9_.-]*[a-z0-9_])?", host
    ):
        raise AdapterError("invalid_host")
    if any(
        not part or part.startswith("-") or part.endswith("-")
        for part in host.split(".")
    ):
        raise AdapterError("invalid_host")
    return host


@dataclass(frozen=True)
class TargetBinding:
    protocol: str
    server: str
    target: str
    credential_type: int
    owner_host: str

    def validate(self, actual_owner_host: str) -> None:
        if normalize_host(self.owner_host) != normalize_host(actual_owner_host):
            raise AdapterError("wrong_owning_host")
        server = normalize_host(self.server)
        if self.credential_type not in (1, 2):
            raise AdapterError("unsupported_credential_type")
        if self.protocol == "smb":
            target_host = (
                self.target[5:]
                if self.target.casefold().startswith("cifs/")
                else self.target
            )
        elif self.protocol == "rdp":
            if not self.target.casefold().startswith("termsrv/"):
                raise AdapterError("target_origin_mismatch")
            target_host = self.target[8:]
        else:
            raise AdapterError("unsupported_protocol")
        try:
            bound_host = normalize_host(target_host)
        except AdapterError:
            raise AdapterError("target_origin_mismatch") from None
        if bound_host != server:
            raise AdapterError("target_origin_mismatch")


def validate_username(
    value: str,
    *,
    native_parser: Callable[[str], tuple[str, str]],
    expected_namespace: str | None = None,
) -> str:
    """Validate syntax, not account existence or password correctness."""
    if not value or value != value.strip():
        raise AdapterError("invalid_whitespace")
    if any(unicodedata.category(c).startswith("C") for c in value):
        raise AdapterError("invalid_control_character")
    if any(c in value for c in "/\u2044\u2215\u29f8\uff0f\uff3c\u2216\u29f5\ufe68"):
        raise AdapterError("invalid_separator")
    if "\\" in value:
        if value.count("\\") != 1:
            raise AdapterError("malformed_namespace")
        namespace, user = value.split("\\", 1)
        if not namespace or namespace == "." or not user:
            raise AdapterError("malformed_namespace")
        if namespace != namespace.strip() or user != user.strip():
            raise AdapterError("invalid_whitespace")
        if expected_namespace and namespace.casefold() != expected_namespace.casefold():
            raise AdapterError("namespace_mismatch")
        form = (
            "microsoft_account"
            if namespace.casefold() == "microsoftaccount"
            else "down_level"
        )
        if form == "microsoft_account":
            local, sep, domain = user.rpartition("@")
            if not local or not sep or not domain or " " in user or "." not in domain:
                raise AdapterError("malformed_microsoft_account")
            normalize_host(domain)
        expected_user, expected_domain = user, namespace
    elif "@" in value:
        if expected_namespace:
            raise AdapterError("namespace_mismatch")
        local, _, domain = value.rpartition("@")
        if not local or not domain or " " in value:
            raise AdapterError("malformed_upn")
        normalize_host(domain)
        form = "upn"
        expected_user, expected_domain = value, ""
    else:
        # Bare names and .\user are ambiguous for a remote server. Use an
        # explicit MACHINE\user form; never guess or fan out account names.
        raise AdapterError("unqualified_username")
    parsed_user, parsed_domain = native_parser(value)
    if (
        parsed_user != expected_user
        or parsed_domain.casefold() != expected_domain.casefold()
    ):
        raise AdapterError("native_parse_mismatch")
    return form


@dataclass(frozen=True)
class Metadata:
    target: str
    credential_type: int
    username: str
    persist: int
    last_written: int
    owner_fingerprint: str


OWNER_FINGERPRINT_RE = re.compile(r"[0-9a-f]{64}", re.IGNORECASE)


class Credential(ctypes.Structure):
    _fields_ = [
        ("Flags", wintypes.DWORD),
        ("Type", wintypes.DWORD),
        ("TargetName", wintypes.LPWSTR),
        ("Comment", wintypes.LPWSTR),
        ("LastWritten", wintypes.FILETIME),
        ("CredentialBlobSize", wintypes.DWORD),
        ("CredentialBlob", ctypes.c_void_p),
        ("Persist", wintypes.DWORD),
        ("AttributeCount", wintypes.DWORD),
        ("Attributes", ctypes.c_void_p),
        ("TargetAlias", wintypes.LPWSTR),
        ("UserName", wintypes.LPWSTR),
    ]


class SID_AND_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", wintypes.DWORD)]


class TOKEN_USER(ctypes.Structure):
    _fields_ = [("User", SID_AND_ATTRIBUTES)]


def owner_fingerprint(host: str, principal_sid: str, session: int) -> str:
    """Derive the non-secret owner binding from the account SID, not its name."""
    return hashlib.sha256(f"{host}\0{principal_sid}\0{session}".encode()).hexdigest()


class WindowsBackend:
    def __init__(self):
        if os.name != "nt":
            raise AdapterError("windows_required")
        self.host = socket.gethostname()
        self.advapi = ctypes.WinDLL("advapi32", use_last_error=True)
        self.credui = ctypes.WinDLL("credui", use_last_error=True)
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.advapi.CredReadW.argtypes = [
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
            ctypes.POINTER(ctypes.POINTER(Credential)),
        ]
        self.advapi.CredReadW.restype = wintypes.BOOL
        self.advapi.CredWriteW.argtypes = [ctypes.POINTER(Credential), wintypes.DWORD]
        self.advapi.CredWriteW.restype = wintypes.BOOL
        self.advapi.CredFree.argtypes = [ctypes.c_void_p]
        self.advapi.CredFree.restype = None
        self.credui.CredUIParseUserNameW.argtypes = [
            wintypes.LPCWSTR,
            wintypes.LPWSTR,
            wintypes.ULONG,
            wintypes.LPWSTR,
            wintypes.ULONG,
        ]
        self.credui.CredUIParseUserNameW.restype = wintypes.DWORD
        self.advapi.OpenProcessToken.argtypes = [
            wintypes.HANDLE,
            wintypes.DWORD,
            ctypes.POINTER(wintypes.HANDLE),
        ]
        self.advapi.OpenProcessToken.restype = wintypes.BOOL
        self.advapi.GetTokenInformation.argtypes = [
            wintypes.HANDLE,
            wintypes.DWORD,
            ctypes.c_void_p,
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
        ]
        self.advapi.GetTokenInformation.restype = wintypes.BOOL
        self.advapi.ConvertSidToStringSidW.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(wintypes.LPWSTR),
        ]
        self.advapi.ConvertSidToStringSidW.restype = wintypes.BOOL
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        self.kernel.CloseHandle.restype = wintypes.BOOL
        self.kernel.LocalFree.argtypes = [ctypes.c_void_p]
        self.kernel.LocalFree.restype = ctypes.c_void_p
        self.kernel.GetCurrentProcess.argtypes = []
        self.kernel.GetCurrentProcess.restype = wintypes.HANDLE
        self.kernel.ProcessIdToSessionId.argtypes = [
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
        ]
        self.kernel.ProcessIdToSessionId.restype = wintypes.BOOL
        session = wintypes.DWORD()
        if not self.kernel.ProcessIdToSessionId(os.getpid(), ctypes.byref(session)):
            raise AdapterError("owner_session_unavailable", ctypes.get_last_error())
        token = wintypes.HANDLE()
        if not self.advapi.OpenProcessToken(
            self.kernel.GetCurrentProcess(), 0x0008, ctypes.byref(token)
        ):
            raise AdapterError("owner_identity_unavailable", ctypes.get_last_error())
        try:
            required = wintypes.DWORD()
            self.advapi.GetTokenInformation(token, 1, None, 0, ctypes.byref(required))
            if not required.value:
                raise AdapterError(
                    "owner_identity_unavailable", ctypes.get_last_error()
                )
            buffer = ctypes.create_string_buffer(required.value)
            if not self.advapi.GetTokenInformation(
                token,
                1,
                buffer,
                required,
                ctypes.byref(required),
            ):
                raise AdapterError(
                    "owner_identity_unavailable", ctypes.get_last_error()
                )
            token_user = ctypes.cast(buffer, ctypes.POINTER(TOKEN_USER)).contents
            sid_text = wintypes.LPWSTR()
            if not self.advapi.ConvertSidToStringSidW(
                token_user.User.Sid, ctypes.byref(sid_text)
            ):
                raise AdapterError(
                    "owner_identity_unavailable", ctypes.get_last_error()
                )
            try:
                sid = sid_text.value
            finally:
                self.kernel.LocalFree(sid_text)
        finally:
            self.kernel.CloseHandle(token)
        self.owner_fingerprint = owner_fingerprint(self.host, sid, session.value)

    def parse_username(self, value: str) -> tuple[str, str]:
        user, domain = ctypes.create_unicode_buffer(1024), ctypes.create_unicode_buffer(
            1024
        )
        result = self.credui.CredUIParseUserNameW(
            value, user, len(user), domain, len(domain)
        )
        if result:
            raise AdapterError("native_username_invalid", int(result))
        return user.value, domain.value

    def _read(self, binding: TargetBinding):
        binding.validate(self.host)
        pointer = ctypes.POINTER(Credential)()
        if not self.advapi.CredReadW(
            binding.target, binding.credential_type, 0, ctypes.byref(pointer)
        ):
            code = ctypes.get_last_error()
            raise AdapterError(
                "credential_not_found" if code == 1168 else "credential_read_failed",
                code,
            )
        return pointer

    def _metadata(self, credential: Credential) -> Metadata:
        return Metadata(
            credential.TargetName or "",
            int(credential.Type),
            credential.UserName or "",
            int(credential.Persist),
            (int(credential.LastWritten.dwHighDateTime) << 32)
            | int(credential.LastWritten.dwLowDateTime),
            self.owner_fingerprint,
        )

    def inspect(self, binding: TargetBinding) -> Metadata:
        pointer = self._read(binding)
        try:
            return self._metadata(pointer.contents)
        finally:
            self.advapi.CredFree(pointer)

    def preserve_blob_write(
        self, binding: TargetBinding, expected: Metadata, username: str
    ) -> None:
        validate_username(
            username,
            native_parser=self.parse_username,
            expected_namespace="MicrosoftAccount",
        )
        if expected.username[
            :17
        ].casefold() != "microsoftaccount/" or username != expected.username.replace(
            "/", "\\", 1
        ):
            raise AdapterError("repair_not_unambiguous")
        pointer = self._read(binding)
        try:
            credential = pointer.contents
            if self._metadata(credential) != expected:
                raise AdapterError("credential_changed_since_inspection")
            if (
                credential.TargetName.casefold() != binding.target.casefold()
                or credential.Type != binding.credential_type
            ):
                raise AdapterError("credential_identity_mismatch")
            credential.UserName = username
            # Do not dereference or copy the blob. Windows preserves its existing
            # bytes by exact TargetName+Type; this cannot create a missing record.
            credential.CredentialBlobSize = 0
            credential.CredentialBlob = None
            if not self.advapi.CredWriteW(
                pointer, 0x1
            ):  # CRED_PRESERVE_CREDENTIAL_BLOB
                raise AdapterError("metadata_write_failed", ctypes.get_last_error())
        finally:
            self.advapi.CredFree(pointer)


def repair_separator(
    binding: TargetBinding,
    backend,
    *,
    apply: bool = False,
    expected_owner_fingerprint: str | None = None,
) -> dict:
    binding.validate(backend.host)
    before = backend.inspect(binding)
    if (
        before.target.casefold() != binding.target.casefold()
        or before.credential_type != binding.credential_type
    ):
        raise AdapterError("credential_identity_mismatch")
    if apply:
        if not expected_owner_fingerprint or not OWNER_FINGERPRINT_RE.fullmatch(
            expected_owner_fingerprint
        ):
            raise AdapterError("expected_owner_fingerprint_required")
        if before.owner_fingerprint.casefold() != expected_owner_fingerprint.casefold():
            raise AdapterError("wrong_expected_owner")
    if before.owner_fingerprint != backend.owner_fingerprint:
        raise AdapterError("wrong_owning_session")
    prefix = "MicrosoftAccount/"
    if before.username[: len(prefix)].casefold() == prefix.casefold():
        proposed = (
            before.username[: len(prefix) - 1] + "\\" + before.username[len(prefix) :]
        )
        form = validate_username(
            proposed,
            native_parser=backend.parse_username,
            expected_namespace="MicrosoftAccount",
        )
        if apply:
            backend.preserve_blob_write(binding, before, proposed)
            after = backend.inspect(binding)
            if (
                after.target,
                after.credential_type,
                after.persist,
                after.owner_fingerprint,
                after.username,
            ) != (
                before.target,
                before.credential_type,
                before.persist,
                before.owner_fingerprint,
                proposed,
            ):
                raise AdapterError("metadata_readback_mismatch")
        status = "repaired" if apply else "repair_available"
    else:
        form = validate_username(before.username, native_parser=backend.parse_username)
        status = "unchanged"
    return {
        "status": status,
        "protocol": binding.protocol,
        "username_form": form,
        "username_redacted": True,
        "owner_fingerprint": before.owner_fingerprint,
        "credential_type": before.credential_type,
        "secret_blob_exported": False,
        "authentication_attempted": False,
        "write_used_preserve_blob": status == "repaired",
    }


def classify_logon_failure(status: str, substatus: str) -> str:
    try:
        pair = (int(status, 16), int(substatus, 16))
    except ValueError:
        return "unclassified"
    if pair == (0xC000006D, 0xC0000064):
        return "account_name_failure"
    if pair == (0xC000006D, 0xC000006A):
        return "password_failure"
    return "unclassified"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", required=True, choices=("smb", "rdp"))
    parser.add_argument("--server", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument(
        "--type", type=int, choices=(1, 2), required=True, dest="credential_type"
    )
    parser.add_argument("--owner-host", required=True)
    parser.add_argument(
        "--expected-owner-fingerprint",
        help="Fingerprint returned by a trusted metadata inspection; required with --apply.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Repair only an unambiguous MicrosoftAccount/ separator; preserve the saved blob.",
    )
    args = parser.parse_args(argv)
    try:
        result = repair_separator(
            TargetBinding(
                args.protocol,
                args.server,
                args.target,
                args.credential_type,
                args.owner_host,
            ),
            WindowsBackend(),
            apply=args.apply,
            expected_owner_fingerprint=args.expected_owner_fingerprint,
        )
    except AdapterError as exc:
        print(
            json.dumps(
                {
                    "status": "error",
                    "code": exc.code,
                    "native_code": exc.native_code,
                    "secret_blob_exported": False,
                    "authentication_attempted": False,
                }
            )
        )
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
