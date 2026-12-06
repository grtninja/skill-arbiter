"""Render the PC Control live local-agent tool matrix."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from skill_arbiter.local_agent_tool_contract import build_local_agent_tool_matrix  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live-state", required=True, help="PC Control JSON snapshot captured from live state")
    parser.add_argument("--json-out", required=True)
    parser.add_argument("--md-out", default="")
    args = parser.parse_args()
    state = json.loads(Path(args.live_state).read_text(encoding="utf-8"))
    if not isinstance(state, dict):
        raise SystemExit("live-state root must be an object")
    matrix = build_local_agent_tool_matrix(state)
    Path(args.json_out).write_text(json.dumps(matrix, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if args.md_out:
        lines = ["# Local-agent tool matrix", "", f"Send enabled: **{matrix['send_enabled']}**", "", "## Providers"]
        lines.extend(f"- {row['provider_id']}: enabled={row['enabled']} endpoint={row['endpoint']} errors={','.join(row['errors']) or 'none'}" for row in matrix["providers"])
        lines.extend(["", "## Integrations"])
        lines.extend(f"- {row['name']}: enabled={row['enabled']} optional={row['optional']} allowed_tools={','.join(row['allowed_tools']) or 'none'} errors={','.join(row['errors']) or 'none'}" for row in matrix["integrations"])
        lines.extend(["", "## Operations"])
        lines.extend(f"- {name}: {enabled}" for name, enabled in matrix["operations"].items())
        Path(args.md_out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
