---
name: browser-automation
description: Route browser automation requests through STARFRAME visible-surface,
  connector, and privacy gates without stealing focus or executing third-party browser
  code directly.
metadata:
  author: grtninja
  canonical_source: https://github.com/grtninja/skill-arbiter
  third_party_reference: OpenClaw public-shape rewrite; local reference path redacted
---

# Browser Automation

Use this skill when a STARFRAME local-agent lane needs browser context, page inspection, authenticated-profile awareness, or web UI evidence while Eddie's visible desktop and private stack surfaces must stay protected.

This is a STARFRAME local rewrite of an OpenClaw browser-automation reference. It is not a direct upstream install and does not authorize Playwright, visible browser control, credential capture, public posting, or focus stealing by default.

## Owns

- Selecting the safest browser evidence lane: connector-only, existing PC Control bridge, Chrome/Edge profile-aware surface, or explicit Eddie-approved visible operation.
- Recording visible operator-surface requirements before claiming browser-backed success.
- Sanitizing URLs, page titles, route outputs, and local evidence so private paths, tokens, cookies, and profile data do not leak.
- Keeping browser work attached to the active implementation lane instead of drifting into unrelated web automation.

## Does not own

- Permission to start visible browser windows, steal focus, or disrupt Eddie's game.
- Permission to use Playwright as a default path; Playwright remains quarantined unless a scoped local guard admits it.
- Permission to post comments, submit forms, make purchases, push branches, or mutate third-party accounts without Eddie's explicit authorization.
- Direct execution of third-party browser automation code.

## Workflow

1. Classify the request as evidence-only, read-only interaction, authenticated-profile inspection, or mutation.
2. Prefer connector/API evidence first when it satisfies the lane.
3. If a browser surface is required, use an existing governed PC Control or ChatGPT/Edge bridge route that preserves hidden/no-focus behavior.
4. Require visible-app acceptance plus local route proof before claiming the browser-backed lane is live.
5. Strip cookies, tokens, profile paths, local filesystem paths, and account-private details from route outputs and ledgers.
6. For mutations, stop at a review/authorization gate unless Eddie explicitly scoped the action.
7. Emit a compact evidence record with the route used, acceptance status, blocked actions, and next `ZZ. ALWAYS RECHECK THE OPEN WORK AND LOOK FOR MORE TO DO` action.

## Runtime acceptance shape

```json
{
  "skill": "browser-automation",
  "browser_lane": "connector|pc_control_bridge|edge_bridge|manual_visible_authorized",
  "visible_app_acceptance_required": true,
  "focus_steal_allowed": false,
  "playwright_default_allowed": false,
  "mutation_allowed": false,
  "sanitized_evidence_tokens": [],
  "blocked_on": null
}
```

## STARFRAME gates

- Backend-only health is not browser automation acceptance.
- Use Windows-visible evidence paths for final artifacts.
- Keep local profile/cookie/session details private.
- Keep browser automation tied to the repo/app lane that requested it.
- Use skill-auditor and skill-arbiter-lockdown-admission before admission or runtime consumption.

## Related skills

- `chatgpt-desktop-direct-ops` for ChatGPT Desktop/Edge bridge operations.
- `desktop-startup-acceptance` for visible app acceptance checks.
- `openclaw-runtime-contract-guard` for reference-only OpenClaw boundaries.
- `skill-auditor` and `skill-arbiter-lockdown-admission` for admission.
