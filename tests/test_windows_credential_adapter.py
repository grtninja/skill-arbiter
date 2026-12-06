"""Conformance tests. Native tests create/use/delete only unique synthetic records."""

import ctypes
import hmac
import importlib.util
import json
import os
import secrets
import sys
import uuid
from ctypes import wintypes
from dataclasses import replace
from pathlib import Path

import pytest

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "skill-candidates/1password/scripts/windows_credential_adapter.py"
)
SPEC = importlib.util.spec_from_file_location(
    "windows_credential_adapter_tested", SOURCE
)
adapter = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = adapter
SPEC.loader.exec_module(adapter)


def parser(value):
    if "\\" in value:
        domain, user = value.split("\\", 1)
        return user, domain
    return value, ""


def test_owner_fingerprint_distinguishes_same_name_different_principals():
    first = adapter.owner_fingerprint("CLIENT", "S-1-5-21-100-200-300-400", 7)
    second = adapter.owner_fingerprint("CLIENT", "S-1-5-21-101-201-301-401", 7)
    assert first != second
    assert first != adapter.owner_fingerprint("CLIENT", "S-1-5-21-100-200-300-400", 8)


def test_provider_discovery_and_release_record_describe_native_workflow():
    root = Path(__file__).resolve().parents[1]
    metadata = (root / "skill-candidates/1password/agents/openai.yaml").read_text(
        encoding="utf-8"
    )
    catalog = (root / "skill-catalog.md").read_text(encoding="utf-8")
    changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "Windows credential metadata" in metadata
    assert "do not require vault sign-in" in metadata
    assert "repair existing Windows credential username metadata" in catalog
    assert "New Skill Unlocked: 1password" in changelog
    assert "1password Leveled up to 2" in changelog


@pytest.mark.parametrize(
    ("value", "form"),
    [
        (r"MicrosoftAccount\user@example.com", "microsoft_account"),
        ("user@example.com", "upn"),
        ("user@alias@example.com", "upn"),
        (r"SERVER\local-user", "down_level"),
        (r"DOMAIN\domain-user", "down_level"),
    ],
)
def test_valid_forms(value, form):
    assert adapter.validate_username(value, native_parser=parser) == form


@pytest.mark.parametrize(
    "value",
    [
        "MicrosoftAccount/user@example.com",
        "DOMAIN/user",
        "MicrosoftAccount\u2215user@example.com",
        "DOMAIN\uff3cuser",
        "DOMAIN\u2216user",
        "",
        " ",
        " user@example.com",
        "user@example.com ",
        "MicrosoftAccount\\",
        "\\user",
        r"DOMAIN\extra\user",
        r".\user",
        "user",
        "user\u200b@example.com",
        "user\n@example.com",
    ],
)
def test_invalid_names_never_reach_native_parser_or_authentication(value):
    def must_not_parse(_value):
        raise AssertionError("invalid syntax reached native parser")

    with pytest.raises(adapter.AdapterError):
        adapter.validate_username(value, native_parser=must_not_parse)


def test_expected_namespace_and_native_parser_are_both_enforced():
    with pytest.raises(adapter.AdapterError, match="namespace_mismatch"):
        adapter.validate_username(
            r"OTHER\user", native_parser=parser, expected_namespace="SERVER"
        )
    with pytest.raises(adapter.AdapterError, match="native_parse_mismatch"):
        adapter.validate_username(
            r"DOMAIN\user", native_parser=lambda _value: ("different", "DOMAIN")
        )


def binding(**kwargs):
    defaults = {
        "protocol": "smb",
        "server": "server.invalid",
        "target": "server.invalid",
        "credential_type": 2,
        "owner_host": "CLIENT",
    }
    return adapter.TargetBinding(**(defaults | kwargs))


@pytest.mark.parametrize(
    "target", ["server.invalid", "SERVER.INVALID.", "cifs/server.invalid"]
)
def test_exact_smb_origins_accept_normal_windows_forms(target):
    binding(target=target).validate("client")


@pytest.mark.parametrize(
    "kwargs",
    [
        {"target": "similar-server.invalid"},
        {"target": "server.invalid.attacker.invalid"},
        {"target": "*.invalid"},
        {"target": "TERMSRV/server.invalid"},
        {"target": "http://server.invalid"},
        {"owner_host": "OTHER"},
        {"credential_type": 3},
        {"protocol": "browser"},
    ],
)
def test_wrong_target_type_protocol_or_owner_refused(kwargs):
    with pytest.raises(adapter.AdapterError):
        binding(**kwargs).validate("CLIENT")


def test_rdp_has_distinct_exact_origin_namespace():
    binding(protocol="rdp", target="TERMSRV/server.invalid").validate("CLIENT")
    with pytest.raises(adapter.AdapterError, match="target_origin_mismatch"):
        binding(protocol="rdp").validate("CLIENT")


class FakeBackend:
    host = "CLIENT"
    owner_fingerprint = "a" * 64
    parse_username = staticmethod(parser)

    def __init__(self, username="MicrosoftAccount/user@example.com"):
        self.record = adapter.Metadata(
            "server.invalid", 2, username, 2, 1, self.owner_fingerprint
        )
        self.writes = []

    def inspect(self, _binding):
        return self.record

    def preserve_blob_write(self, _binding, expected, username):
        if self.record != expected:
            raise adapter.AdapterError("credential_changed_since_inspection")
        self.writes.append(username)
        self.record = replace(
            expected, username=username, last_written=expected.last_written + 1
        )


def _cli_args(*extra):
    return [
        "--protocol",
        "smb",
        "--server",
        "server.invalid",
        "--target",
        "server.invalid",
        "--type",
        "2",
        "--owner-host",
        "CLIENT",
        *extra,
    ]


def test_cli_apply_requires_expected_owner_and_never_reaches_write(monkeypatch, capsys):
    backend = FakeBackend()
    monkeypatch.setattr(adapter, "WindowsBackend", lambda: backend)
    assert adapter.main(_cli_args("--apply")) == 1
    assert backend.writes == []
    assert '"code": "expected_owner_fingerprint_required"' in capsys.readouterr().out

    assert (
        adapter.main(_cli_args("--apply", "--expected-owner-fingerprint", "b" * 64))
        == 1
    )
    assert backend.writes == []
    assert '"code": "wrong_expected_owner"' in capsys.readouterr().out


def test_cli_inspect_only_remains_usable_without_expected_owner(monkeypatch, capsys):
    backend = FakeBackend()
    monkeypatch.setattr(adapter, "WindowsBackend", lambda: backend)
    assert adapter.main(_cli_args()) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["status"] == "repair_available"
    assert backend.writes == []


def test_dry_run_write_and_idempotency_do_not_disclose_identity():
    backend = FakeBackend()
    assert adapter.repair_separator(binding(), backend)["status"] == "repair_available"
    assert backend.writes == []
    result = adapter.repair_separator(
        binding(),
        backend,
        apply=True,
        expected_owner_fingerprint=backend.owner_fingerprint,
    )
    assert result["status"] == "repaired"
    assert backend.writes == [r"MicrosoftAccount\user@example.com"]
    text = json.dumps(result)
    assert "user@example.com" not in text
    assert result["secret_blob_exported"] is False
    assert result["authentication_attempted"] is False
    assert (
        adapter.repair_separator(
            binding(),
            backend,
            apply=True,
            expected_owner_fingerprint=backend.owner_fingerprint,
        )["status"]
        == "unchanged"
    )
    assert len(backend.writes) == 1


def test_apply_requires_independently_supplied_owner_fingerprint():
    backend = FakeBackend()
    with pytest.raises(
        adapter.AdapterError, match="expected_owner_fingerprint_required"
    ):
        adapter.repair_separator(binding(), backend, apply=True)
    assert backend.writes == []


def test_apply_rejects_different_expected_owner_before_write():
    backend = FakeBackend()
    with pytest.raises(adapter.AdapterError, match="wrong_expected_owner"):
        adapter.repair_separator(
            binding(),
            backend,
            apply=True,
            expected_owner_fingerprint="b" * 64,
        )
    assert backend.writes == []


@pytest.mark.parametrize("field", ["target", "credential_type", "owner_fingerprint"])
def test_conflicting_metadata_never_writes(field):
    backend = FakeBackend()
    backend.record = replace(
        backend.record, **{field: 1 if field == "credential_type" else "conflict"}
    )
    with pytest.raises(adapter.AdapterError):
        adapter.repair_separator(
            binding(),
            backend,
            apply=True,
            expected_owner_fingerprint=backend.owner_fingerprint,
        )
    assert backend.writes == []


@pytest.mark.parametrize(
    "username",
    [
        "DOMAIN/user",
        "MicrosoftAccount//user@example.com",
        "MicrosoftAccount/user",
        "MicrosoftAccount/user\n@example.com",
    ],
)
def test_ambiguous_or_still_invalid_repair_never_writes(username):
    backend = FakeBackend(username)
    with pytest.raises(adapter.AdapterError):
        adapter.repair_separator(
            binding(),
            backend,
            apply=True,
            expected_owner_fingerprint=backend.owner_fingerprint,
        )
    assert backend.writes == []


def test_failure_classification_distinguishes_account_from_password():
    assert (
        adapter.classify_logon_failure("0xc000006d", "0xc0000064")
        == "account_name_failure"
    )
    assert (
        adapter.classify_logon_failure("0xc000006d", "0xc000006a") == "password_failure"
    )
    assert adapter.classify_logon_failure("unknown", "unknown") == "unclassified"


@pytest.mark.skipif(
    os.name != "nt", reason="Windows native conformance runs on the target host"
)
@pytest.mark.parametrize("credential_type", [1, 2])
def test_native_windows_preserves_synthetic_blob_and_exact_target(
    credential_type, capsys
):
    backend = adapter.WindowsBackend()
    target = "credential-adapter-test-" + uuid.uuid4().hex + ".invalid"
    selected = adapter.TargetBinding(
        "smb", target, target, credential_type, backend.host
    )
    sentinel = secrets.token_urlsafe(20).encode("utf-16-le")
    blob = (ctypes.c_ubyte * len(sentinel)).from_buffer_copy(sentinel)
    record = adapter.Credential()
    record.Type = credential_type
    record.TargetName = target
    record.UserName = "MicrosoftAccount/user@example.com"
    record.Persist = 1  # Current logon session only; never an existing real record.
    record.CredentialBlobSize = len(sentinel)
    record.CredentialBlob = ctypes.cast(blob, ctypes.c_void_p)
    if not backend.advapi.CredWriteW(ctypes.byref(record), 0):
        raise AssertionError(
            f"Synthetic record creation failed: {ctypes.get_last_error()}"
        )
    try:
        native_write = backend.advapi.CredWriteW
        observed_writes = []

        def observed_write(pointer, flags):
            observed_writes.append(
                (
                    flags,
                    pointer.contents.CredentialBlobSize,
                    pointer.contents.CredentialBlob,
                )
            )
            return native_write(pointer, flags)

        backend.advapi.CredWriteW = observed_write
        result = adapter.repair_separator(
            selected,
            backend,
            apply=True,
            expected_owner_fingerprint=backend.owner_fingerprint,
        )
        assert result["status"] == "repaired"
        assert observed_writes == [(1, 0, None)]
        pointer = backend._read(selected)
        try:
            if credential_type == 1:
                # Only our random generic fixture is readable. Never print it.
                retained = ctypes.string_at(
                    pointer.contents.CredentialBlob, pointer.contents.CredentialBlobSize
                )
                if not hmac.compare_digest(sentinel, retained):
                    raise AssertionError("Synthetic credential blob was not preserved")
            else:
                # Microsoft restricts DOMAIN_PASSWORD blob reads to authentication
                # packages. Zero here is redaction, not proof of a lost password.
                # The real native write above must use the preserve flag/zero size.
                assert pointer.contents.CredentialBlobSize == 0
        finally:
            backend.advapi.CredFree(pointer)
        assert (
            adapter.repair_separator(
                selected,
                backend,
                apply=True,
                expected_owner_fingerprint=backend.owner_fingerprint,
            )["status"]
            == "unchanged"
        )
        assert len(observed_writes) == 1
        captured = capsys.readouterr()
        assert not captured.out and not captured.err
    finally:
        backend.advapi.CredDeleteW.argtypes = [
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
        ]
        backend.advapi.CredDeleteW.restype = wintypes.BOOL
        if not target.startswith("credential-adapter-test-") or not target.endswith(
            ".invalid"
        ):
            raise AssertionError("Synthetic cleanup target mismatch")
        if not backend.advapi.CredDeleteW(target, credential_type, 0):
            raise AssertionError(f"Synthetic cleanup failed: {ctypes.get_last_error()}")
