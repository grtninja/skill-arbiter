# Local Skill Alias Admission Boundary

## Supported resolution

- Preserve the current `.system` skill as the canonical upstream name.
- Preserve every local skill artifact and relocate the complete tree to the
  namespaced folder required by the current skill structure.
- Namespace the local frontmatter name and visible agent label to match that
  folder exactly.
- Pin both sides so later Codex app or local overlay changes trigger review.

## Not authorized

- Deleting or disabling either skill.
- Editing `.system` or managed plugin cache content.
- Global or row-specific relaxation of folder/name validation.
- Treating a renamed entrypoint as runtime or output acceptance.
- Replacing a complete local folder through a partial candidate install.

## Candidate-first invariant

The validator accepts exclusions and file overrides so the exact namespaced
candidate can replace the simulated legacy entrypoint inside the complete live
inventory before any live folder moves. The post-apply run must use neither.
