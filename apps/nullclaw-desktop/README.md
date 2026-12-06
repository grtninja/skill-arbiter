# Skill Arbiter local operator-console candidate (2026-08-03)

Candidate-only rebuild derived from the canonical private authoring repository's `apps/nullclaw-desktop` tree. The source worktree was not changed by the rebuild.

## Material changes

- Rebrands the document/window identity as **Skill Arbiter · Local Operator Console** and uses a dedicated candidate app ID.
- Adds a persistent operator status surface with explicit backend, agent, required-service, inventory, advisor, and next-action cards.
- Publishes real `/v1/health` and inventory refresh payloads into the status surface instead of deriving readiness from static shell text.
- Keeps the evidence panels visible; no dynamic home layer hides the inventory or governance workflow.
- Adds a single **Refresh live state** action. It reads health first, then attempts the guarded inventory refresh and reports partial/degraded results without autonomous retries or dispatch.
- Disables mutation controls fail-closed until the Electron backend reports `ready`; destructive actions retain existing confirmation gates.

## Validation boundary

No launch, restart, backend spawn, model load, public action, commit, push, or canonical repo mutation is part of this candidate. The candidate is validated with static contract tests and Node syntax checks only.
