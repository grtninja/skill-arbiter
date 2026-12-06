---
name: starframe-quest-fbx-to-vrma-convert
description: Execute the FBX to VRMA Convert quest chain — admitted source to structurally valid VRMA 1.0.
---

# Starframe Quest: FBX to VRMA Convert

This skill is a **candidate**. It must be audited and admitted before it is treated as a default chain step.

## Contract source of truth

The immutable upstream evidence for this quest is:

- `plugins/quest-chains/fbx-to-vrma-convert/1.0.0/chain.json`

Never edit the chain in place. A changed quest ships as a new chain version (new `1.0.0`-style directory), never a silent in-place mutation. The chain file is read-only at runtime; the runtime writes status (`pending`/`done`/`failed`/`skipped`) against checkpoint IDs, never into the file.

## Workflow

Run the master loop in stage order, one checkpoint at a time:

1. **receive_task** (`admit-source`): admit the source through `skill-hub` — identity, hash, license and intended-use state, FBX version, skeleton and animation inventory, privacy classification, accepted conversion profile.
2. **plan** (`plan-conversion-profile`): fix the retarget profile and mapping with `skill-hub` and `multitask-orchestrator` — coordinate, unit, axis, and scale transformations; root-motion policy; frame rate and timing treatment.
3. **set_goal** (`set-conversion-goal`): set the VRMA 1.0 artifact goal with `skill-hub` and `request-loopback-resume`, naming the intended consumer.
4. **entry_skill** (`enter-converter`): enter the converter; record the exact converter version and the pinned decoder version evidence before touching source bytes.
5. **chain** (`decode-fbx`): run the proprietary decode through `skill-common-sense-engineering` (sanity gate) and `usage-watcher` (usage gate), producing the embedded glTF intermediate.
6. **chain** (`construct-vrma`): construct the animation-only VRMA container with `session-logs` (history recall) and `skill-auditor` — Mixamo humanoid mapping, channel filtering, binary compaction — then atomic write plus SHA-256 provenance manifest.
7. **fail_closed_or_complete** (`validate-structurally`): run the strict structural/numeric validator with `skill-enforcer` and `skill-trust-ledger`. A pass yields `STRUCTURALLY_VALID`; nothing auto-promotes to Unity verification or runtime acceptance.
8. **recheck — the critic** (`recheck-evidence-states`): the critic verifies the run against the chain's completion criteria with `skill-auditor` and `request-loopback-resume`. It records a verdict with evidence. Completion requires a FULL PLUGIN PROGRESSION to the `complete` terminal state AND an acceptable critic pass: fail-closed is a valid loop terminal but NOT a completion — it routes to retry, and no XP accrues on fail-closed. XP accrues only on an acceptable critic pass.
9. **repeat** (`continue-loop`): loop back through `skill-hub` with open work carried forward.

Checkpoint statuses the runtime expects: `pending`, `done`, `failed`, `skipped`.

## Fail-closed rules

- Every conversion result carries independent stage records; conversion does not auto-promote Unity verification or runtime acceptance.
- The validator pass applies to the exact written candidate; a rebuilt artifact revalidates.
- Third-party executables and SDK binaries stay in their declared local dependency locations; source control records manifests and hashes, never binaries.
- Private assets, credentials, and machine-local paths stay inside their authorized local artifact locations.

## Boundaries

- Windows-first CLI work. Unity verification and runtime acceptance are separate, later lanes with their own evidence.
- Do not push commits or merge; this skill produces conversion candidates, it does not ship them.
- Test and packaging steps route through `skill-auditor` and `skill-arbiter-lockdown-admission`.

## Final gate: user acceptance + evidence capture

The critic's pass is necessary but not sufficient — this chain's output is visual. The quest completes on Eddie's visual sign-off with the screenshot captured. No screenshot + no explicit sign-off = no completion, no XP; the chain loops back through skill-hub.
