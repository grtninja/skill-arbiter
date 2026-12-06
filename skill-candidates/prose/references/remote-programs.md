# Remote Program Handling

Use this reference only when the user explicitly wants to run a remote `.prose` program or registry reference.

## Supported Inputs

- Direct URL to a `.prose` file
- Registry shorthand in `handle/slug` form
- Local file path

## Resolution Rules

| Input | Resolution |
| --- | --- |
| Starts with `http://` or `https://` | Fetch directly from the provided URL |
| Contains `/` but no protocol | Resolve through the registry host `https://p.prose.md/{path}` |
| Otherwise | Treat as a local file path |

## Remote Examples

```bash
# Direct URL
prose run https://raw.githubusercontent.com/openprose/prose/main/skills/open-prose/examples/48-habit-miner.prose

# Registry shorthand
prose run irl-danb/habit-miner
prose run alice/code-review
```

The same resolution rules apply to `use` statements inside `.prose` files:

```prose
use "https://example.com/my-program.prose"
use "alice/research" as research
```

## Guardrails

- Remote execution is review-first and should not be assumed from a plain `prose run <file>` request.
- Confirm the source before fetching when the input is not already trusted by the user.
- Keep fetched content local and deterministic for the rest of the run.
