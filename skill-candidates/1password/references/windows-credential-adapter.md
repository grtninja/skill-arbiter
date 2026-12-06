# Windows credential metadata adapter

Use the owning machine's normal Windows user session. This tool has no remote
execution or authentication capability. It operates on one explicitly bound
Credential Manager target and type, not similar hostnames or an entire vault.

The adapter supports SMB host/CIFS targets and RDP TERMSRV targets, credential
types 1 (generic) and 2 (domain password). Other protocols/types are unsupported,
not silently routed through a generic adapter. It preserves the Unix broker
workflow and does not require 1Password to repair existing Windows metadata.

```powershell
python "$env:CODEX_HOME/skills/1password/scripts/windows_credential_adapter.py" `
  --protocol smb --server NAS_HOST --target NAS_HOST --type 2 `
  --owner-host CLIENT_HOST
```

Use the actual **existing** target/type, obtained through Windows Credential
Manager or a metadata-only host-local inspection. Do not try guessed usernames or
create duplicate target aliases. The command above inspects without writing.
Retain the `owner_fingerprint` from a trusted inspection in the intended Windows
user session. Add `--apply --expected-owner-fingerprint <trusted-owner-fingerprint>`
to correct only `MicrosoftAccount/user@example.com` to
`MicrosoftAccount\user@example.com`. The fingerprint is non-secret identity
metadata, not an API key, network password, or new approval requirement. It binds
the operation to the already intended owner. Do not satisfy it by inspecting an
unverified replacement account/session and blindly adopting that new fingerprint.
Version 2.0.1 binds the fingerprint to the Windows account SID as well as the host
and session. Do not reuse older name-based fingerprints; inspect once in the
intended current session to establish this binding. This is an adapter migration,
not a request for a new password or repeated operator approval for each file.
Valid existing forms are unchanged. The
adapter does not choose a new account, trim arbitrary identity text, normalize
Unicode lookalikes, rotate a password or delete/recreate a record.

Validation covers explicit domain/machine down-level names, UPNs and the Windows
MicrosoftAccount namespace, followed by native `CredUIParseUserNameW`. Bare names
and `.\user` are ambiguous for a remote target; use the explicit machine namespace.
Syntax success does not prove an account exists or a password works.

## Exact write contract

1. Require the expected owning host and independently supplied expected Windows
   owner/session fingerprint; reject a missing or different value before a write.
2. Read only the selected target/type's non-secret fields.
3. Validate the proposed unambiguous separator repair through the native parser.
4. Re-read and compare identity, username, persistence and modification time.
5. Change only `UserName`; set `CredentialBlobSize=0`, `CredentialBlob=NULL` and
   invoke `CredWriteW` with `CRED_PRESERVE_CREDENTIAL_BLOB`.
6. Read back non-secret metadata. Missing records and changed identities are
   errors, not invitations to create a credential or request its password.

The program never dereferences a credential blob. Its JSON output redacts the
username and contains no password, token, credential value or authentication
attempt. It starts no service, shell window or network connection.

Microsoft restricts `CRED_TYPE_DOMAIN_PASSWORD` blob reads to authentication
packages. A zero visible blob size from `CredReadW` is **not** evidence that a
password is empty or was lost. Conformance tests verify the real preserve flag
and zero write fields for domain credentials; exact byte preservation is tested
only with a unique synthetic generic credential. No user's blob is read.

After repair, the source-machine owner performs the intended ordinary SMB/RDP
operation using Windows' saved credential. For NAS acceptance, use File Explorer
and the intended shares: list/read and, where permitted, create/rename/delete a
small temporary file. Do not report remote acceptance from server-side checks.
Do not close unrelated SMB sessions or alter shares, firewall rules or keys.

For event 4625 with status `0xc000006d`, substatus `0xc0000064` identifies an
account-name failure; `0xc000006a` is the distinct password-failure case. Preserve
that distinction rather than demanding a new password from an account-name error.

## Conformance

From the private authoring repo, run:

```powershell
python -m pytest tests/test_windows_credential_adapter.py -q
```

Native cases run on Windows and create/delete only unique `.invalid`, session-only
synthetic targets. No real credentials or network authentication are tested.
Non-Windows CI skips those native cases; it must not be reported as Windows-native
acceptance. Source-host execution and actual share use remain separate gates.

Primary contracts: [CredWriteW](https://learn.microsoft.com/en-us/windows/win32/api/wincred/nf-wincred-credwritew),
[CREDENTIALW](https://learn.microsoft.com/en-us/windows/win32/api/wincred/ns-wincred-credentialw),
[CredUIParseUserNameW](https://learn.microsoft.com/en-us/windows/win32/api/wincred/nf-wincred-creduiparseusernamew),
[Windows user name formats](https://learn.microsoft.com/en-us/windows/win32/secauthn/user-name-formats).
