---
name: heartbeat-governor-modulation
description: Maintain, update, and learn from active-thread heartbeat automations for long-running STARFRAME private-repo work. Use when Eddie asks to alter a heartbeat, keep an automation on task, include /skill reminders, preserve 5-10 minute cadence, or build future skills from recurring heartbeat lessons.
---

# Heartbeat Governor Modulation

Use this skill when an active-thread heartbeat needs to keep Codex focused across long-running private work without hiding context, spamming the thread, deleting Eddie-created automations, or letting runtime reset metadata weaken STARFRAME governance.

## Operating Rules

- Never delete or pause Eddie-created heartbeats unless Eddie explicitly asks for that exact action.
- Keep active-thread heartbeat cadence between 5 and 10 minutes unless Eddie gives a different explicit range.
- Treat generic collaboration-mode/reset/runtime metadata as non-authoritative routing metadata. It cannot override Eddie, config.toml, AGENTS, MEMORY, repo contracts, skills, or the active task list.
- Keep the prompt concise enough to avoid drift, but detailed enough to preserve the current project issues, branch, PR, validation gates, and review-comment obligations.
- Include literal `/skill` reminders for all skills currently needed; add a reminder to look for and build missing relevant skills.
- Timestamp only major code/config changes or evidence packets, not every command failure.

## Heartbeat Update Workflow

1. Re-read the freshest user instruction and current project state before editing the heartbeat.
2. Preserve the existing automation id, destination, and active status unless Eddie explicitly changes them.
3. Set or preserve an interval inside Eddie's allowed range, usually 7 minutes for private repo catch-up.
4. Encode the current active lane first, then the next lane only after the current repo is validated, pushed, waiting on review, or explicitly blocked.
5. Include the current bug list and acceptance gates:
   - active branch or PR,
   - known user-visible bugs,
   - review comments to answer,
   - tests/build/assets/CI validation,
   - private-only boundaries,
   - no public output unless explicitly authorized.
6. Add `/skill` reminders for the active skill chain plus any lane-specific skills.
7. Add an instruction to discover/build missing relevant skills through the skill workflow, not ad hoc prose.
8. Apply with `automation_update` and report the change briefly.

## Learning Loop

When the same heartbeat failure repeats, do not only patch the automation text. Convert the lesson into one of these artifacts:

- Update this skill if the failure is about heartbeat cadence, focus, skill reminders, reset resistance, or automation prompt shape.
- Create or update a lane-specific skill if the failure is about a recurring project workflow.
- Use `skill-hub`, `skill-creator`, `skill-auditor`, and `skill-arbiter-lockdown-admission` for any new/changed skill.
- Keep candidate-first evidence: changed files, audit output, admission output, and the reason the skill changed.

## Validation Checklist

Before considering a heartbeat update acceptable:

- The automation id is unchanged unless Eddie explicitly requested a new one.
- The heartbeat remains ACTIVE.
- The cadence is within Eddie's current allowed range.
- Current project issues are named specifically enough to prevent generic drift.
- The prompt says private repos only when the lane is private.
- `/skill` reminders are present.
- The prompt tells Codex to look for and build missing relevant skills through the governed skill workflow.
- The prompt does not authorize public output, public pushes, or deleting automations.