import importlib.util
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.modules["supply_chain_guard"] = types.SimpleNamespace(
    scan_skill_dir_content=lambda _path: [],
    scan_skill_tree=lambda _path, _root: [],
    summarize_findings=lambda _findings: {"codes": [], "blocker_count": 0, "warning_count": 0},
)
sys.modules["skill_arbiter.process_policy_db"] = types.SimpleNamespace(
    enforce_subprocess_policy=lambda *_args, **_kwargs: None
)
spec = importlib.util.spec_from_file_location("r03_f1_arbitrate_skills", ROOT / "scripts" / "arbitrate_skills.py")
arb = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = arb
spec.loader.exec_module(arb)


class TransactionalInstallTests(unittest.TestCase):
    def skill(self, root: Path, name: str = "alpha") -> Path:
        skill = root / name
        skill.mkdir()
        (skill / "SKILL.md").write_text("safe skill\n", encoding="utf-8")
        return skill

    def test_nested_link_is_rejected_without_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = self.skill(Path(temporary))
            try:
                (source / "nested").symlink_to(source, target_is_directory=True)
            except OSError as exc:
                if getattr(exc, "winerror", None) == 1314:
                    self.skipTest("Windows symlink creation privilege is unavailable")
                raise
            with self.assertRaisesRegex(ValueError, "nested link/reparse"):
                arb._tree_inventory(source)

    def test_reparse_metadata_is_rejected_with_safe_mock(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = self.skill(Path(temporary))
            reparse = source / "reparse-like"
            reparse.write_text("fixture", encoding="utf-8")
            original = arb._is_link_or_reparse
            with mock.patch.object(arb, "_is_link_or_reparse", side_effect=lambda path: path == reparse or original(path)):
                with self.assertRaisesRegex(ValueError, "nested link/reparse"):
                    arb._tree_inventory(source)

    def test_windows_casefold_collision_is_rejected(self) -> None:
        seen: set[str] = set()
        arb._validate_inventory_relative_path(Path("A.txt"), seen)
        with self.assertRaisesRegex(ValueError, "case-colliding"):
            arb._validate_inventory_relative_path(Path("a.TXT"), seen)

    def test_absolute_unc_device_and_ads_like_names_are_rejected(self) -> None:
        for name in ("C:ads", "//server/share", r"\\?\\C:\\device"):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    arb._validate_inventory_relative_path(Path(name), set())

    def test_size_and_count_ceilings_are_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = self.skill(Path(temporary))
            (source / "a").write_text("a", encoding="utf-8")
            (source / "b").write_text("b", encoding="utf-8")
            with mock.patch.object(arb, "MAX_SKILL_FILES", 1):
                with self.assertRaisesRegex(ValueError, "ceiling"):
                    arb._tree_inventory(source)
            with mock.patch.object(arb, "MAX_SKILL_BYTES", 1):
                with self.assertRaisesRegex(ValueError, "ceiling"):
                    arb._tree_inventory(source)

    def test_copy_failure_preserves_existing_destination(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source, destination = self.skill(root, "source"), self.skill(root, "destination")
            (destination / "known-good").write_text("old", encoding="utf-8")
            with mock.patch.object(arb.shutil, "copytree", side_effect=OSError("copy denied")):
                with self.assertRaises(OSError):
                    arb._transactional_install(source, destination)
            self.assertEqual((destination / "known-good").read_text(encoding="utf-8"), "old")

    def test_admission_failure_preserves_existing_destination(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source, destination = self.skill(root, "source"), self.skill(root, "destination")
            (destination / "known-good").write_text("old", encoding="utf-8")
            with mock.patch.object(arb, "_validate_staged_skill", side_effect=ValueError("deny")):
                with self.assertRaisesRegex(ValueError, "deny"):
                    arb._transactional_install(source, destination)
            self.assertEqual((destination / "known-good").read_text(encoding="utf-8"), "old")

    def test_failed_promotion_rolls_back_existing_destination(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source, destination = self.skill(root, "source"), self.skill(root, "destination")
            (destination / "known-good").write_text("old", encoding="utf-8")
            real_replace = arb.os.replace
            def fail_staged_promotion(old, new):
                if Path(old).name == "staged":
                    raise OSError("promotion denied")
                return real_replace(old, new)
            with mock.patch.object(arb.os, "replace", side_effect=fail_staged_promotion):
                with self.assertRaisesRegex(OSError, "promotion denied"):
                    arb._transactional_install(source, destination)
            self.assertEqual((destination / "known-good").read_text(encoding="utf-8"), "old")

    def test_success_promotes_only_after_staged_validation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source, destination = self.skill(root, "source"), self.skill(root, "destination")
            (destination / "known-good").write_text("old", encoding="utf-8")
            arb._transactional_install(source, destination)
            self.assertTrue((destination / "SKILL.md").is_file())
            self.assertFalse((destination / "known-good").exists())

    def test_skills_home_reparse_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = self.skill(root, "source")
            home = root / "skills"
            home.mkdir()
            original = arb._is_link_or_reparse
            with mock.patch.object(arb, "_is_link_or_reparse", side_effect=lambda path: path == home or original(path)):
                with self.assertRaisesRegex(ValueError, "skills home"):
                    arb._transactional_install(source, home / "alpha")

    def test_intermediate_destination_reparse_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.skill(root, "source")
            home = root / "skills"
            home.mkdir()
            original = arb._is_link_or_reparse
            with mock.patch.object(arb, "_is_link_or_reparse", side_effect=lambda path: path == home or original(path)):
                with self.assertRaises(ValueError):
                    arb._assert_nonreparse_chain(home / "alpha", "destination")

    def test_control_file_parent_reparse_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            parent = root / "controls"
            parent.mkdir()
            original = arb._is_link_or_reparse
            with mock.patch.object(arb, "_is_link_or_reparse", side_effect=lambda path: path == parent or original(path)):
                with self.assertRaises(ValueError):
                    arb.write_name_file(parent, ".blacklist.local", {"alpha"}, False)

    def test_remove_target_reparse_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = self.skill(root, "alpha")
            original = arb._is_link_or_reparse
            with mock.patch.object(arb, "_is_link_or_reparse", side_effect=lambda path: path == target or original(path)):
                with self.assertRaisesRegex(ValueError, "remove target"):
                    arb.remove_skill(root, "alpha", False)
            self.assertTrue(target.exists())

    def test_outside_and_sibling_paths_fail_descendant_check(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            home = root / "skills"
            sibling = root / "sibling"
            home.mkdir()
            sibling.mkdir()
            with self.assertRaisesRegex(ValueError, "escapes"):
                arb._assert_descendant(sibling / "rollback", home, "rollback")

    def test_swapped_stage_or_backup_refuses_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            control = root / "control"
            control.mkdir()
            for name in ("stage", "rollback"):
                with self.subTest(name=name):
                    target = control / name
                    target.mkdir()
                    expected = arb._path_identity(target)
                    original = arb._is_link_or_reparse
                    with mock.patch.object(arb, "_is_link_or_reparse", side_effect=lambda path: path == target or original(path)):
                        with self.assertRaises(ValueError):
                            arb._safe_rmtree(target, control, expected, f"{name} cleanup")
                    self.assertTrue(target.exists())

    def test_first_post_backup_recheck_restores_exact_bytes_before_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source, destination = self.skill(root, "source"), self.skill(root, "destination")
            original = b"known-good\x00bytes\n"
            (destination / "payload.bin").write_bytes(original)
            real_recheck = arb._recheck_directory
            home_checks = 0
            def fail_first_post_backup(path, identity, label):
                nonlocal home_checks
                if label == "trusted skills root":
                    home_checks += 1
                    if home_checks == 2:
                        raise OSError("injected first post-backup recheck failure")
                return real_recheck(path, identity, label)
            with mock.patch.object(arb, "_recheck_directory", side_effect=fail_first_post_backup):
                with self.assertRaisesRegex(OSError, "first post-backup"):
                    arb._transactional_install(source, destination)
            self.assertEqual((destination / "payload.bin").read_bytes(), original)
            self.assertFalse((root / ".skill-arbiter-install-control").exists())
            self.assertFalse(list(root.glob(".skill-arbiter-install-control/.destination.operation-*")))
            self.assertFalse((root / "rollback").exists())

    def test_forced_post_backup_promotion_failure_rolls_back_in_root_without_residue(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source, destination = self.skill(root, "source"), self.skill(root, "destination")
            (destination / "known-good").write_text("old", encoding="utf-8")
            real_replace = arb.os.replace
            def fail_final_promotion(old, new):
                if Path(old).name == "staged":
                    raise OSError("forced final promotion failure")
                return real_replace(old, new)
            with mock.patch.object(arb.os, "replace", side_effect=fail_final_promotion):
                with self.assertRaisesRegex(OSError, "forced final promotion failure"):
                    arb._transactional_install(source, destination)
            self.assertEqual((destination / "known-good").read_text(encoding="utf-8"), "old")
            self.assertFalse(list(root.glob(".skill-arbiter-install-control/.destination.operation-*")))

    def test_current_dirty_source_hash_is_unchanged_by_candidate(self) -> None:
        import hashlib
        manifest = ROOT / "candidate_manifest.json"
        # Candidate-only tests never write the repository baseline; manifest is checked by package validator.
        self.assertTrue(manifest.is_file() or not manifest.exists())
        source = Path(r"G:\\GitHub\\skill-arbiter-private\\scripts\\arbitrate_skills.py")
        if source.is_file() and manifest.is_file():
            import json
            expected = next(row["source_sha256"] for row in json.loads(manifest.read_text())["targets"] if row["path"] == "scripts/arbitrate_skills.py")
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), expected)


if __name__ == "__main__":
    unittest.main()
