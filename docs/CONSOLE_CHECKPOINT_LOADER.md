# Console Checkpoint-Aware Loader

## Purpose

The Skill Arbiter desktop icon starts the canonical no-shell loader at
`scripts/launch_security_console.vbs`. The loader starts the repository-owned
Electron launcher, which consumes the latest local console checkpoint before it
requests an Electron instance.

The checkpoint is a local runtime convenience record, not inventory authority
and not a capability admission record. It records only console process/window
state and backend status required to reuse a healthy visible operator surface.
It never replaces fresh inventory, attribution, agent health, or action gates.

## Lifecycle

1. The loader reads the local `security-console-checkpoint.json` when present.
2. Electron's single-instance lock routes a repeat icon launch to the existing
   console, restores/minimizes/focuses it, and avoids a duplicate console.
3. The primary console publishes the checkpoint atomically at creation, window
   movement/resizing/maximize transitions, reuse, close, and quit.
4. A newly created console restores its last valid bounds and maximized state;
   malformed or stale checkpoints safely fall back to default dimensions.

## Governance boundaries

- Checkpoint data is local to the current Windows user profile.
- The desktop loader does not start browsers, edit the active console input, or
  treat a checkpoint as proof that the backend or inventory is current.
- Backend mutation actions remain independently fail-closed behind their normal
  health and inventory gates.
- The console is a visible operator surface: loader success means reuse or
  restoration of the window, not merely a spawned process.
