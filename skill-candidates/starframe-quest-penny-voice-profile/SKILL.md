---
name: starframe-quest-penny-voice-profile
description: Execute the Penny Voice Profile quest chain — sample curation to governed Penny Velvet Ember profile.
---

# Starframe Quest: Penny Voice Profile

This skill is a **candidate**. It must be audited and admitted before it is treated as a default chain step.

## Contract source of truth

The immutable upstream evidence for this quest is:

- `plugins/quest-chains/penny-voice-profile/1.0.0/chain.json`

Never edit the chain in place. A changed quest ships as a new chain version (new `1.0.0`-style directory), never a silent in-place mutation. The chain file is read-only at runtime; the runtime writes status (`pending`/`done`/`failed`/`skipped`) against checkpoint IDs, never into the file.

## Workflow

Run the master loop in stage order, one checkpoint at a time:

1. **receive_task** (`receive-voice-intent`): receive the operator's voice research intent through `skill-hub`, naming the Penny Velvet Ember target.
2. **plan** (`plan-voice-study`): fix the study plan with `skill-hub` and `multitask-orchestrator` — admitted source scope, TTS adapter identity, eval prompts and references.
3. **set_goal** (`set-voice-goal`): set the governed-profile goal with `skill-hub` and `request-loopback-resume`, naming the official artifact.
4. **entry_skill** (`enter-voice-lab`): enter the Voice Lab; record the voice stack contract and adapter script identity.
5. **chain** (`curate-sample-set`): curate the sample set through `skill-common-sense-engineering` (sanity gate) and `session-logs` (history recall) — source manifest, file hashes, transcript hashes, consent and intended-use state.
6. **chain** (`apply-tts-adapter`): apply the TTS adapter under `usage-watcher` (usage gate) and `skill-auditor`. Generated previews are local-only artifacts.
7. **chain** (`eval-against-profile`): evaluate with `skill-trust-ledger` — blind or structured listening comparisons plus objective acoustic metrics (pitch, formant, timing, prosody) against the Penny Velvet Ember profile.
8. **fail_closed_or_complete** (`govern-profile`): govern the profile with `skill-enforcer` and `skill-trust-ledger`. Admission requires attributable profile identity and consumer contract sync.
9. **recheck — the critic** (`critic-verdict`): the critic verifies the run against the chain's completion criteria with `skill-auditor` and `request-loopback-resume`. It records a verdict with evidence. Completion requires a FULL PLUGIN PROGRESSION to the `complete` terminal state AND an acceptable critic pass: fail-closed is a valid loop terminal but NOT a completion — it routes to retry, and no XP accrues on fail-closed. XP accrues only on an acceptable critic pass.
10. **repeat** (`continue-loop`): loop back through `skill-hub` with open work carried forward.

Checkpoint statuses the runtime expects: `pending`, `done`, `failed`, `skipped`.

## Fail-closed rules

- A failed listening eval fails the checkpoint; the profile does not advance on a failed eval.
- Raw audio, ASR transcripts, and generated samples never enter git. A dry-run commit that shows any audio-like extension fails the checkpoint.
- Legacy aliases migrate forward through the current voice contract only with explicit compatibility evidence.
- Remote transfer or sample publication requires the operator's exact source, destination, payload, privacy, licensing, consent, and receipt authorization.

## Boundaries

- Local-only voice research. Penny Voice Lab is the voice authority; consumers receive approved identifiers, hashes, settings, and profile metadata — never raw samples.
- Do not push commits or merge; this skill advances profiles, it does not ship them.
- Test and packaging steps route through `skill-auditor` and `skill-arbiter-lockdown-admission`.
