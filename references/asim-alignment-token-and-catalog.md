# ASIM alignment R6: one token story + proven catalog refresh

This document is told identically in `skill-arbiter-private` and
`Starframe-PC-Control`. It corrects the investigation premise it
supersedes: there are not two token stories. There is **one token, read
by two code paths** — and one catalog-refresh link that is manual, not
automatic. Both facts below are verified against `origin/main` code,
not asserted from the investigation notes.

## The one token

The single agent token is:

- `SKILL_ARBITER_AGENT_TOKEN` (environment variable), else
- the file token at `%LOCALAPPDATA%/SkillArbiterNullClaw/agent-token`
  (on non-Windows layouts, the Arbiter `state_root()` equivalent).

### What an agent must present on each path

- **To Arbiter mutation routes** (`skill_arbiter/agent_auth.py`):
  `Authorization: Bearer <token>` or the `X-Skill-Arbiter-Token` header,
  carrying either the environment token or the file token. Arbiter
  accepts both when both exist and differ
  (`valid_agent_tokens()`), and compares in constant time
  (`mutation_authorized()`).
- **From SPC to Arbiter** (`Starframe-PC-Control`
  `app/skill_execution_bridge.py`, via
  `app/local_agent_skill_runtime.py::_skill_arbiter_agent_token()`):
  SPC presents `Authorization: Bearer <token>` to Arbiter at
  `http://127.0.0.1:17665`. There is no separate SPC bridge token and
  no second secret to provision: SPC reads the same environment
  variable, else the same file path.

### The exact seam (real differences, not papered over)

1. **SPC never generates a token.** Only the Arbiter side generates
   one (`ensure_agent_token()` creates the file token when neither
   source exists). If SPC finds neither source, its reader returns an
   empty string and the bridge fails with
   `skill_arbiter_auth_unavailable` (usage recording fails with
   `skill_arbiter_token_unavailable`). A host that runs SPC without
   ever running the Arbiter server has no token until the Arbiter
   side creates one.
2. **SPC sends Bearer only.** It never sends the `X-Skill-Arbiter-Token`
   alternate header the Arbiter server also accepts.
3. **SPC presents one token; Arbiter accepts two.** SPC sends the
   environment token when set, otherwise the file token. The Arbiter
   server would also accept the other one, but SPC never presents it.
   Rotating one source without the other therefore changes what SPC
   presents while leaving the other valid on the server side — rotate
   both, or unset the environment variable so the file token is the
   single source.
4. **SPC's reader is a reimplementation, not an import.** The env-var
   name and file path are duplicated in
   `app/local_agent_skill_runtime.py`. If either changes on one side,
   the other side silently stops matching. Treat the pair as one
   contract; this document is its home.

No token value, token-generation secret, or live credential is changed
by this track. Docs and validation only.

## The catalog refresh: writer, trigger, and the open gap

- **Approved set (SPC execution side):** SPC
  `app/local_agent_status_glue.py::load_local_agent_skill_catalog()`
  builds `approved_inventory` from the governance snapshot's
  `control_state.whitelist` + `control_state.immutable`.
- **Admitted set (Arbiter side):** the live install control files
  `~/.codex/skills/.whitelist.local` + `.immutable.local` — the same
  files Arbiter's `skill_arbiter/candidate_parity.py` and
  `plugin_overlays.py` read as admission evidence.
- **Writer (established from code):** SPC
  `scripts/check_skill_arbiter_governance.py --apply` regenerates
  `evidence/skill_arbiter_governance.json` through the guarded writer
  (`scripts/skill_arbiter_governance_writer.py`: compare-and-swap on
  the audited preimage SHA-256 plus an owner-directive bundle). Its
  sources are the live `.whitelist.local` / `.immutable.local` files,
  the installed skill set, and the skill provenance ledger.
- **Refresh trigger (established from code):** a manual operator run
  (SPC `INSTRUCTIONS.md` checklist) or SPC
  `scripts/run_full_system_skills_audit.py`, which invokes the check
  script. **There is no automatic trigger on Arbiter admission and no
  SPC startup refresh** — SPC `app/main.py` has no FastAPI lifespan
  hook to attach one to, and Arbiter admission
  (`scripts/arbitrate_skills.py`) has no post-admission hook that
  regenerates SPC governance. That is the remaining open gap, stated
  plainly: until such a hook exists, an admission that is not followed
  by a governance refresh leaves SPC executing the old approved set.
- **Fail-closed guard shipped with this track:** the catalog-parity
  validator (Arbiter `skill_arbiter/catalog_parity.py` +
  `scripts/check_catalog_parity.py`; SPC mirror
  `app/catalog_parity.py` + `scripts/check_catalog_parity.py`).
  It checks catalog approved set ≡ Arbiter admitted set and fails
  closed — exit 1, `ok: false` — on any mismatch, on either side
  being empty, and on non-passing governance. Run it:
  - after every admission, before relying on SPC execution, and
  - on SPC startup (operator checklist step; automatic process-start
    enforcement awaits the lifespan hook named above).
  - SPC additionally enforces it on the execution path: every catalog
    load reads the live control files when present and attaches the
    parity report, and the skill-execution bridge refuses to prepare
    a task when the attached report fails (`catalog_parity_failed`).
    On a host with no live control files, the report is absent and
    behavior is unchanged — the validator, not a silent default, is
    the enforcement on such hosts.

## Where the pieces live

- Arbiter token server side: `skill_arbiter/agent_auth.py`,
  `skill_arbiter/paths.py::agent_token_path()`.
- SPC token client side: `app/local_agent_skill_runtime.py`
  (`_skill_arbiter_agent_token()`), `app/skill_execution_bridge.py`
  (`_skill_arbiter_post_json()`).
- Governance writer: SPC `scripts/check_skill_arbiter_governance.py`
  (`--apply`) + `scripts/skill_arbiter_governance_writer.py`.
- Parity validator: Arbiter `skill_arbiter/catalog_parity.py` +
  `scripts/check_catalog_parity.py` (+ `tests/test_catalog_parity.py`);
  SPC `app/catalog_parity.py` + `scripts/check_catalog_parity.py`
  (+ `tests/test_catalog_parity.py`), wired through
  `app/local_agent_status_glue.py`,
  `app/local_agent_runtime_extracted.py`, and
  `app/skill_execution_bridge.py`.
