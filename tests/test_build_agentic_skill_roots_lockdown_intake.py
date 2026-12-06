from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build_agentic_skill_roots_lockdown_intake.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("agentic_skill_roots_intake", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write_skill(root: Path, name: str, frontmatter_name: str | None = None) -> None:
    path = root / name
    path.mkdir(parents=True, exist_ok=True)
    skill_name = frontmatter_name or name
    (path / "SKILL.md").write_text(
        f"---\nname: {skill_name}\ndescription: Fixture {skill_name}\n---\n\n# {skill_name}\n",
        encoding="utf-8",
    )


def _make_fixture(tmp_path: Path) -> tuple[Path, Path]:
    skills_root = tmp_path / "skills"
    source_root = tmp_path / "_3rdParty-Clones"
    skills_root.mkdir()
    source_root.mkdir()
    (skills_root / ".whitelist.local").write_text("stop-slop-starframe-visible-proof-wrapper\n", encoding="utf-8")
    (skills_root / ".immutable.local").write_text("stop-slop-starframe-visible-proof-wrapper\n", encoding="utf-8")
    (skills_root / ".blacklist.local").write_text("", encoding="utf-8")
    _write_skill(skills_root, "stop-slop")
    _write_skill(skills_root, "stop-slop-starframe-visible-proof-wrapper")
    _write_skill(skills_root, "taste-skill", "design-taste-frontend")
    for repo in (
        "stop-slop",
        "taste-skill",
        "last30days-skill",
        "remotion-skills",
        "hyperframes",
        "gstack",
        "graphify",
        "Understand-Anything",
    ):
        repo_root = source_root / repo
        repo_root.mkdir(parents=True)
        (repo_root / "README.md").write_text(f"# {repo}\n", encoding="utf-8")
    (source_root / "graphify" / "pyproject.toml").write_text("[project]\nname='graphify'\n", encoding="utf-8")
    (source_root / "Understand-Anything" / "package.json").write_text('{"name":"understand-anything"}\n', encoding="utf-8")
    return skills_root, source_root


def test_classification_separates_admitted_candidate_and_tool_repos(tmp_path: Path) -> None:
    module = _load_module()
    skills_root, source_root = _make_fixture(tmp_path)

    payload = module.build_map(skills_root=skills_root, source_root=source_root)
    rows = {row["id"]: row for row in payload["rows"]}

    assert rows["stop-slop"]["classification"] == "candidate_skill_installed_needs_audit"
    assert rows["taste"]["classification"] == "candidate_skill_installed_needs_audit"
    assert rows["graphify"]["classification"] == "tool_repo_not_direct_skill"
    assert rows["understand-anything"]["classification"] == "tool_repo_not_direct_skill"
    assert "folder_frontmatter_name_mismatch" in rows["taste"]["admission_blockers"]
    assert any(local["lockdown_admitted"] for local in rows["stop-slop"]["local_skills"])
    assert payload["trust_ledger"]["no_install"] is True
    assert payload["trust_ledger"]["support_evidence_not_completion"] is True


def test_cli_writes_json_and_markdown(tmp_path: Path) -> None:
    skills_root, source_root = _make_fixture(tmp_path)
    out_json = tmp_path / "map.json"
    out_md = tmp_path / "map.md"

    completed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--skills-root",
            str(skills_root),
            "--source-root",
            str(source_root),
            "--json-out",
            str(out_json),
            "--md-out",
            str(out_md),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    data = json.loads(out_json.read_text(encoding="utf-8"))
    assert data["schema"] == "starframe.skill_arbiter.agentic_skill_roots_lockdown_intake.v1"
    assert data["mode"] == "static_no_install_no_update_no_runtime"
    assert "ZZ. ALWAYS RECHECK THE OPEN WORK AND LOOK FOR MORE TO DO" in out_md.read_text(encoding="utf-8")
    printed = json.loads(completed.stdout)
    assert printed["json_sha256"]
