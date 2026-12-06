---
name: media-audio-route-admission
description: Classify local media speech, foley, ambience, music, and mix/mux routes
  into exact admission tasks with smoke-ready, owner-required, or license-gated states.
  Use when Bubble Bath-like media projects need Wan/MultiTalk speech, MMAudio foley,
  MusicGen or ACE-Step music, or repo-owned mix/mux lanes tracked as active admission
  work instead of vague audio blockers.
---

# Media Audio Route Admission

Use this candidate skill when local media quality depends on voice, lip-sync, foley, ambience, or music and the lane needs exact route truth. The output is an admission matrix, not a runtime mutation.

Read `references/lane-matrix.md` for the lane vocabulary and expected fields.

## Core rule

Missing local audio tools are active admission tasks. They are not permission to hide behind a generic blocker, and they are not media acceptance.

Treat local speech, foley, ambience, music, and mix/mux routes as local tools to be used, sharpened, repaired, and validated directly. Treat Wan/MultiTalk speech, MMAudio foley, repo-owned mix/mux, and future local/open-source music lanes as local programs or local models to improve, not as defaults to suppress. Do not broadly route away from them unless an exact unsafe-action blocker is proven.

## Lane model

Track four lanes separately:

- `speech_lipsync`
- `foley_ambience`
- `music_or_sfx`
- `mix_mux`

Each lane gets:

- first action,
- route id,
- status,
- smoke allowed true/false,
- exact missing assets,
- next owner step,
- post-install or post-admission validation.

If Bubble Bath or the current active project is still open, keep every audio route in `active admission task` or `support-only route state`; do not let a smoke-ready audio route silently unlock Black Lingerie or other new-project execution by itself.

## Status vocabulary

- `ready_for_smoke_or_license_verify`
- `owner_install_or_model_admission_required`
- `owner_license_admission_required`
- `executable_present`
- `blocked_missing_assets`
- `license_gate_required`

Do not collapse these into `blocked` unless the exact lane really cannot advance.

## Workflow

1. Read the current project's audio model admission packet, audio admission queue, and asset inventory.
2. Classify each route into one of the allowed statuses.
3. Set the lane first actions:
   - speech first action,
   - foley first action,
   - music first action,
   - first owner-required action.
   - smoke-ready action list for any lane that can advance without pretending the project is already accepted.
4. Record exact missing assets only where they actually exist.
5. Promote smoke-ready routes into explicit next actions.
6. Preserve production boundaries:
   - no queue mutation,
   - no claims of final media acceptance,
   - no public upload,
   - no secret/license handwaving.
7. For high-impact decisions such as route quarantine, broad routing away from local tools, local programs, or local models in the audio stack, or durable downgrade from a smoke-ready route to a blocked state, capture GuardianTrace evidence and require MetaRanker consensus before making the decision durable.

## Required checks

- If `MMAudio` assets are present and smoke is allowed, do not leave a top-level blocker that says no free/local audio route exists.
- If `MMAudio` is missing in a different project state, keep it as an exact admission task with missing asset labels/paths; do not demote it into vague queue status.
- If `MusicGen` or similar route is missing repo/models, record those exact paths.
- If speech route is ready, keep it separate from ambience/music gates.
- If mix/mux is repo-owned and ready, keep it visible as a later lane, not as proof of finished audio.

## Required fields

- `first_action`
- `first_owner_required_action`
- `first_speech_action`
- `first_foley_action`
- `first_music_action`
- `lane_gates`
- `smoke_ready_actions`
- `first_owner_required_missing_assets`
- `ready_for_smoke_or_license_verify_count`
- `owner_install_or_admission_required_count`

## Output policy

Return:

- route matrix,
- exact missing assets,
- first smoke-ready route,
- first owner-required route,
- soundtrack unlock path,
- fail-closed blocker list.

## Guardrails

- Do not call a route admitted just because a repo exists.
- Do not call a route blocked if the required runtime assets are already present.
- Do not let audio route status outrank the active visual acceptance gate.
- Do not mask visual continuity failures with music, foley, or dialogue.
- Do not mutate workers or queues from this skill.
- Do not downgrade a smoke-ready local route into vague blocker language just because another lane still needs owner work.

Any high-impact decision that disables, quarantines, or broadly reroutes a local tool, local program, or local model route must preserve GuardianTrace evidence and MetaRanker consensus in the receipt.

## Validation

Run focused validation for this candidate only:

```bash
python3 "$CODEX_HOME/skills/.system/skill-creator/scripts/quick_validate.py" skill-candidates/media-audio-route-admission
python3 skill-candidates/skill-auditor/scripts/skill_audit.py --skills-root skill-candidates --include-skill media-audio-route-admission --json-out /tmp/media_audio_route_admission_skill_audit.json
python3 scripts/audit_skill_request_neutering.py skill-candidates/media-audio-route-admission --skip-dir .system --json-out /tmp/media_audio_route_admission_request_neutering.json
python3 skill-candidates/skill-auditor/scripts/local_compute_tool_blocker_audit.py --skills-root skill-candidates --include-skill media-audio-route-admission --require-guardiantrace-consensus --json-out /tmp/media_audio_route_admission_local_compute.json
python3 skill-candidates/skill-arbiter-lockdown-admission/scripts/artifact_hygiene_scan.py skill-candidates/media-audio-route-admission --fail-on-found --json-out /tmp/media_audio_route_admission_artifact_hygiene.json
```

## Companion skills

- `$media-next-action-queue-gate`
- `$media-audio-candidate-qc`
- `$media-resource-guarded-redo`
- `$media-output-anchor-qc`
- `$starframe-adult-mode-media-governance`
- `$local-compute-usage`
