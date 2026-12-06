---
name: 1password
metadata:
  author: "grtninja"
  canonical_source: "https://github.com/grtninja/skill-arbiter"
  version: "2.0.1"
description: "Use 1Password CLI with platform-native app integration and exact target binding, validate and repair existing Windows credential username metadata without exporting its secret, or authenticate authorized provider sessions (e.g. Bugcrowd) via desktop app/browser integration without exposing secrets to the model."
---

# 1Password Credential Broker

1Password is the authoritative secret store for Forgekeeper Studios. Use this
skill automatically whenever an authorized workflow needs an existing login,
MFA/TOTP value, recovery factor, API credential, or exact-origin browser
session. Eddie must not have to retrieve or paste credentials manually.

## Windows-first authority

- `references/get-started.md` (install + app integration + sign-in flow)
- `references/cli-examples.md` (real `op` examples)
- `references/windows-credential-adapter.md` (Windows/SMB/RDP metadata-only repair)

## Windows-first authority

- Windows PowerShell and the installed 1Password desktop application are the
  canonical local surfaces.
- A Linux, WSL, or `tmux` session is not required for ordinary Windows use.
- Prefer the 1Password browser extension or **Open & Fill** for interactive web
  login because the model never needs to receive the credential value.
- Use `op` only when a CLI-bound workflow genuinely requires it. Verify
  `op --version`, desktop integration, and an unlocked app before proceeding.
- Follow current official 1Password CLI guidance rather than guessing install
  or sign-in commands.

## Authorized provider-login workflow

## CLI workflow

1. Check OS + shell.
2. Verify CLI present: `op --version`.
3. Confirm desktop app integration is enabled (per get-started) and the app is unlocked.
4. Select the platform path: native PowerShell plus 1Password desktop/Windows Hello on Windows; a fresh dedicated tmux session on macOS/Linux. Do not make Unix tmux a Windows dependency.
5. Sign in / authorize on the selected platform: `op signin` (expect the app's own approval prompt; never capture its secret material).
6. Verify access: `op whoami` (must succeed before broker operations; redact account identifiers from durable outputs).
7. If multiple accounts: use `--account` or `OP_ACCOUNT`.

For an already-saved Windows credential with an account-name syntax defect, use
the native metadata adapter instead. It needs neither a vault read nor 1Password
sign-in. It is not authority to replace the secret broker, rotate a password,
create accounts or add credentials. Use only the exact destination/type on its
owning Windows machine and user session. Apply mode additionally binds to the
independent owner fingerprint retained from a trusted inspection of that intended
session; this is non-secret identity metadata, not a new credential or LAN key.

## tmux session on macOS/Linux (T-Max)

On macOS/Linux, the shell tool uses a fresh TTY per command. To avoid re-prompts and failures, run `op` inside a dedicated tmux session with a fresh socket/session name. This section does not apply to native Windows PowerShell.

## Authorized provider-login workflow

1. Verify the requested provider, exact HTTPS origin, account purpose, and
   current operator authorization.
2. Locate the matching 1Password item by non-secret metadata only: title,
   website/domain, vault label, and account label. Do not read or print secret
   fields merely to prove the item exists.
3. Navigate to the exact provider origin in the visible authorized browser.
4. Trigger 1Password browser autofill or **Open & Fill**. Do not copy or type the
   raw password through model context, logs, shell history, repository files,
   screenshots, or the system clipboard.
5. Complete MFA through the stored 1Password TOTP/autofill or the enrolled
   security-key/biometric method. Never expose the one-time code to the model.
6. If Windows Hello, biometric presence, a hardware key, or an unlock prompt is
   required, preserve the page and ask only for that bounded physical approval.
7. Verify successful sign-in from non-secret provider UI state: provider origin,
   account/profile label, program access, and timestamp.
8. Record a redacted authentication receipt containing only machine/task,
   provider origin, account-label hash or opaque item reference, method used,
   timestamp, and success/failure reason.
9. Credential authorization and report-submission authorization are separate.
   Signing in may prepare the report; the exact payload/evidence approval still
   governs the final external submission.

## Bugcrowd route

For an authorized Bugcrowd researcher workflow:

- select the existing Bugcrowd login item stored in 1Password;
- use the exact Bugcrowd HTTPS sign-in page and 1Password autofill;
- complete mandatory Bugcrowd MFA through the enrolled 1Password TOTP,
  biometric/security-key, or other configured factor;
- verify the intended researcher profile and access to the exact OpenAI Security
  or OpenAI Safety engagement before filling a report;
- never create a replacement Bugcrowd account merely because the existing item
  was not immediately found;
- never expose Bugcrowd credentials, session cookies, MFA codes, recovery codes,
  or authenticated page storage to ChatGPT/Codex output.

## CLI-bound secret use

When a non-browser tool genuinely needs a stored secret:

- prefer `op run`, `op inject`, secret references, or a narrow 1Password shell
  plugin so the secret exists only in the authorized child process;
- scope access to the exact account, vault, item, field, command, and lifetime;
- do not use `op item get --reveal` for convenience;
- do not write resolved `.env`, config, token, cookie, or credential files;
- do not echo environment variables or enable verbose tracing around secrets;
- destroy any short-lived process environment when the command exits.

- Never paste secrets into logs, chat, or code.
- Prefer `op run` / `op inject` over writing secrets to disk.
- If sign-in without app integration is needed, use `op account add`.
- If a command returns "account is not signed in", re-run `op signin` on the selected platform and authorize in the app.
- On macOS/Linux, use a dedicated tmux session for `op`; use the native Windows path on Windows, not an unnecessary WSL dependency.
- Validate username syntax and exact destination binding before SMB/RDP use. A malformed `MicrosoftAccount/user@example.com` is an account-name defect, not evidence of a bad password.
- Native metadata repair is opt-in with `--apply`, idempotent, and limited to the unambiguous MicrosoftAccount forward-slash separator. Supply `--expected-owner-fingerprint` from the intended session's trusted inspection, never from an unverified replacement context. Preserve the saved blob with the Windows API flag; never read, export, rotate or recreate it.
- Keep configured, installed, enabled, invokable and destination-capable states separate. Neither a vendor label nor an installed CLI proves authentication or target support.

## Failure behavior

Fail closed and preserve the workflow state when:

- the vault is locked;
- desktop integration is unavailable;
- the exact provider origin is ambiguous or mismatched;
- more than one plausible login item exists and identity cannot be resolved from
  non-secret metadata;
- MFA requires unavailable physical presence;
- the authenticated account or engagement cannot be verified;
- a tool would expose raw secret material to the model, logs, clipboard, files,
  screenshots, or repository history.

Report the precise blocker without reporting the secret. Never classify a
locked or unavailable vault as permission to abandon the disclosure case or ask
Eddie to paste credentials into chat.
