---
name: "app-shots"
metadata:
  author: "grtninja"
  canonical_source: "https://github.com/grtninja/skill-arbiter"
description: "Capture task-specific, operator-visible proof from the live Windows application surface, preserving app identity, window title, timestamp, acceptance target, provenance, and privacy boundaries; use for UI acceptance evidence rather than backend receipts or arbitrary desktop screenshots."
---

# App Shots

Use this skill when a task needs a screenshot proving what the operator could
actually see in a specific application at a specific acceptance checkpoint.

## Capture contract

1. Name the exact application and visible window/title before capture.
2. State the acceptance target being proved (for example, a rendered control,
   selected model, queued job, or user-visible result).
3. Capture the live app surface through the existing Windows computer-use or PC
   Control capture capability. Prefer an app/window-scoped capture; do not
   invent an external screenshot service or treat a backend API response as a
   visual substitute.
4. Record capture timestamp, Windows-visible output path, capture mechanism,
   app identity/window title, acceptance target, and source/provenance in the
   handoff or evidence record next to the image.
5. Visually inspect the captured image and reject it if the target is absent,
   stale, occluded, or not attributable to the named application.

## Evidence boundaries

- An app shot is task-specific visual evidence from the live application state.
- It is not an arbitrary full-desktop screenshot, a filename, a backend log,
  an API receipt, a process list, or a health endpoint.
- Backend and process evidence may support the shot, but never replace the
  required operator-visible proof.
- If the intended app/window cannot be captured or the image cannot be
  visually inspected, report the acceptance gap rather than fabricating proof.

## Privacy and provenance

- Keep captures on Windows-visible private paths approved for the task; do not
  upload them or place them in public repos, public PRs, or remote services.
- Before saving or attaching, inspect for credentials, tokens, personal data,
  client material, private prompts, unrelated chat, or other enclave content.
  Crop or redact only those unrelated/private regions without hiding the
  acceptance target, and record that redaction in the provenance note.
- Preserve the original locally when policy permits; attach only the reviewed
  derivative when the original contains unrelated private content.
- Do not use a screenshot to expose secrets or to bypass an app's access
  controls.

## Output record

Return or store a compact record with:

```text
app_shot: <Windows-visible image path>
app_identity: <application>
window_title: <visible title>
captured_at: <timestamp with timezone>
acceptance_target: <what the image proves>
capture_surface: <Windows computer-use or PC Control surface>
provenance: <task/run/checkpoint reference>
redactions: <none or exact reviewed regions>
visual_qc: pass|fail and reason
```

## Scope boundary

Use this skill only for operator-visible application-state proof. Do not use it
to replace app operation, backend diagnosis, arbitrary desktop capture, or
security-sensitive evidence handling.

If the capture lane is unavailable, preserve the exact failure and route back
through `$skill-hub` for a narrower admitted capture path; do not substitute
logs or dashboards for the requested app shot.
