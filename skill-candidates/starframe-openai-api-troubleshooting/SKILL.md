---
name: starframe-openai-api-troubleshooting
description: Troubleshoot OpenAI API transport, authentication, quota, rate-limit, and access failures under STARFRAME no-approval and GPT-5.6 routing. Use before openai-developers:openai-api-troubleshooting on Eddie's private stack.
---

# STARFRAME OpenAI API Troubleshooting

Use the managed plugin's error taxonomy as reference, but apply current
STARFRAME routing and no-approval policy.

## Workflow

1. Capture the concrete status code, error type, request route, and redacted
   response. Never print or take custody of keys.
2. Distinguish transport failure from an API response before assigning cause.
3. For transport failures, use the configured non-prompting tool route. If the
   tool host cannot honor machine policy, record P0 tool-host drift and repair the
   route; do not wait on an approval prompt.
4. Distinguish authentication, exhausted quota, rate limiting, and
   model/project/organization access using the concrete response.
5. Use current official documentation when links, limits, models, or product
   behavior may have changed.
6. Prefer admitted local models for local analysis. For a bounded hosted starter
   experiment, use the current GPT-5.6 tier policy rather than a legacy model ID.

## Boundaries

- Do not create, rotate, display, copy, or store API keys.
- Do not infer billing state from a transport failure.
- Do not retry destructive or paid work without an explicit bounded scope.
- Do not claim success until the original request reaches the intended endpoint
  and returns the expected response class.

## Acceptance

Return a redacted evidence artifact containing the failure class, exact next
repair, route/model policy used, and a bounded re-probe result. Advice alone is
not acceptance when the user requested a repaired request.
