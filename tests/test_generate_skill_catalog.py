from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


def _load_module():
    repo_root = Path(__file__).resolve().parents[1]
    script_path = repo_root / "scripts" / "generate_skill_catalog.py"
    spec = importlib.util.spec_from_file_location("generate_skill_catalog", script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"failed to load module at {script_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class GenerateSkillCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_module()

    def test_main_writes_catalog_and_vscode_matrix(self) -> None:
        payload = {
            "generated_at": "2026-04-11T07:00:00Z",
            "skills": [
                {
                    "name": "demo-skill",
                    "source_type": "overlay_candidate_installed",
                    "ownership": "repo_owned",
                    "legitimacy_status": "owned_trusted",
                    "local_presence": "installed",
                    "drift_state": "ok",
                    "risk_class": "trusted",
                    "recommended_action": "keep",
                    "author": "grtninja",
                    "canonical_source": "https://github.com/grtninja/skill-arbiter",
                }
            ],
            "sources": [
                {
                    "source_id": "demo-source",
                    "source_type": "overlay_candidate",
                    "origin": "demo",
                    "version_or_commit": "abc123",
                    "local_presence": "installed",
                    "risk_class": "trusted",
                    "recommended_action": "keep",
                }
            ],
            "incidents": [],
            "recent_work_skills": ["demo-skill"],
            "legitimacy_summary": {
                "official_trusted": 0,
                "owned_trusted": 1,
                "needs_review": 0,
                "blocked_hostile": 0,
            },
            "interop_sources": [
                {
                    "source_id": "demo-interop",
                    "compatibility_surface": "local",
                    "local_presence": "installed",
                    "notes": ["ok"],
                }
            ],
            "incident_count": 0,
        }
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(tmp)
            (repo_root / "references").mkdir(parents=True, exist_ok=True)
            (repo_root / "SKILL.md").write_text(
                "\n".join(
                    [
                        "---",
                        "name: skill-arbiter",
                        "author: grtninja",
                        "canonical_source: https://github.com/grtninja/skill-arbiter",
                        "description: repo root skill",
                        "---",
                        "",
                        "# Demo",
                        "",
                    ]
                ),
                encoding="utf-8",
            )
            candidate_dir = repo_root / "skill-candidates" / "demo-skill"
            candidate_dir.mkdir(parents=True, exist_ok=True)
            (candidate_dir / "SKILL.md").write_text(
                "\n".join(
                    [
                        "---",
                        "name: demo-skill",
                        "author: grtninja",
                        "canonical_source: https://github.com/grtninja/skill-arbiter",
                        "description: demo candidate skill",
                        "---",
                        "",
                        "# Demo Skill",
                        "",
                    ]
                ),
                encoding="utf-8",
            )
            with (
                mock.patch.object(self.mod, "REPO_ROOT", repo_root),
                mock.patch.object(self.mod, "build_inventory_snapshot", return_value=payload),
                mock.patch.object(self.mod, "render_vscode_matrix", return_value="# matrix\n") as render_matrix,
                mock.patch.dict("os.environ", {"SKILL_CATALOG_GENERATED_AT": "2026-08-22T00:00:00Z"}),
            ):
                rc = self.mod.main()

            self.assertEqual(rc, 0)
            repo_catalog_path = repo_root / "skill-catalog.md"
            catalog_path = repo_root / "references" / "skill-catalog.md"
            matrix_path = repo_root / "references" / "vscode-codex-skill-update-matrix.md"
            self.assertTrue(repo_catalog_path.is_file())
            self.assertTrue(catalog_path.is_file())
            self.assertEqual(matrix_path.read_text(encoding="utf-8"), "# matrix\n")
            repo_catalog_text = repo_catalog_path.read_text(encoding="utf-8")
            catalog_text = catalog_path.read_text(encoding="utf-8")
            self.assertIn("# skill-arbiter Skill Catalog", repo_catalog_text)
            self.assertIn("`demo-skill`", repo_catalog_text)
            self.assertIn("https://github.com/grtninja/skill-arbiter", repo_catalog_text)
            self.assertIn("# NullClaw Skill Catalog", catalog_text)
            self.assertIn("`demo-skill`", catalog_text)
            self.assertIn("grtninja", catalog_text)
            self.assertEqual(render_matrix.call_args.args[0]["generated_at"], "2026-08-22T00:00:00Z")

    def test_repo_catalog_includes_untracked_candidate_skill_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(tmp)
            (repo_root / "SKILL.md").write_text(
                "\n".join(
                    [
                        "---",
                        "name: skill-arbiter",
                        "description: repo root skill",
                        "---",
                        "",
                    ]
                ),
                encoding="utf-8",
            )
            candidate_dir = repo_root / "skill-candidates" / "live-sync-candidate"
            candidate_dir.mkdir(parents=True, exist_ok=True)
            (candidate_dir / "SKILL.md").write_text(
                "\n".join(
                    [
                        "---",
                        "name: live-sync-candidate",
                        "description: newly admitted but not yet committed candidate",
                        "---",
                        "",
                    ]
                ),
                encoding="utf-8",
            )
            subprocess.run(["git", "init"], cwd=repo_root, check=True, stdout=subprocess.DEVNULL)
            subprocess.run(["git", "add", "SKILL.md"], cwd=repo_root, check=True, stdout=subprocess.DEVNULL)

            entries = self.mod.collect_repo_skill_index(repo_root)

        names = {entry["name"] for entry in entries}
        self.assertIn("skill-arbiter", names)
        self.assertIn("live-sync-candidate", names)

    def test_markdown_cells_escape_injection_syntax(self) -> None:
        malicious = "![badge](https://evil.example/x.svg) <script>alert(1)</script> | `code`"

        escaped = self.mod._md_cell(malicious)

        self.assertNotIn("![badge](", escaped)
        self.assertNotIn("<script>", escaped)
        self.assertNotIn(" | ", escaped)
        self.assertIn("\\!", escaped)
        self.assertIn("\\[badge\\]\\(https://evil.example/x.svg\\)", escaped)
        self.assertIn("&lt;script&gt;alert\\(1\\)&lt;/script&gt;", escaped)
        self.assertIn("\\|", escaped)

    def test_render_catalog_sanitizes_public_table_values(self) -> None:
        payload = {
            "generated_at": "2026-04-11T07:00:00Z",
            "skills": [
                {
                    "name": "demo-skill",
                    "source_type": "overlay_candidate_installed",
                    "ownership": "repo_owned",
                    "legitimacy_status": "owned_trusted",
                    "local_presence": "installed",
                    "drift_state": "ok",
                    "risk_class": "trusted",
                    "recommended_action": "keep",
                    "author": "![a](https://evil.example/a.svg)",
                    "canonical_source": "[click](https://evil.example)",
                }
            ],
            "sources": [
                {
                    "source_id": "source|break",
                    "source_type": "overlay_candidate",
                    "origin": "<script>alert(1)</script>",
                    "version_or_commit": "abc123",
                    "local_presence": "installed",
                    "risk_class": "trusted",
                    "recommended_action": "keep",
                }
            ],
            "incidents": [
                {
                    "severity": "high",
                    "subject": "[x](https://evil.example)",
                    "ownership": "repo_owned",
                    "legitimacy_status": "needs_review",
                    "summary": "![img](https://evil.example/i.svg)",
                }
            ],
            "recent_work_skills": ["[recent](https://evil.example)"],
            "legitimacy_summary": {},
            "interop_sources": [
                {
                    "source_id": "interop",
                    "compatibility_surface": "local",
                    "local_presence": "installed",
                    "notes": ["![note](https://evil.example/n.svg)"],
                }
            ],
        }

        text = self.mod.render_catalog(payload)

        self.assertNotIn("![a](", text)
        self.assertNotIn("[click](", text)
        self.assertNotIn("<script>", text)
        self.assertNotIn("![img](", text)
        self.assertNotIn("[recent](", text)
        self.assertNotIn("![note](", text)
        self.assertIn("\\[click\\]\\(https://evil.example\\)", text)
        self.assertIn("source\\\\|break", text)
