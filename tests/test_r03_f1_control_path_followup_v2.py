import ast
import contextlib
import ctypes
import importlib.util
import io
import os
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
spec = importlib.util.spec_from_file_location(
    "r03_f1_control_path_followup_v2",
    ROOT / "scripts" / "arbitrate_skills.py",
)
arb = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = arb
spec.loader.exec_module(arb)


class ControlPathFollowupV2Tests(unittest.TestCase):
    def test_filename_under_admitted_home_is_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            self.assertEqual(
                arb._admit_control_file(home, ".blacklist.local", "control file"),
                home / ".blacklist.local",
            )

    def test_absolute_traversal_separator_device_and_ambiguous_names_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            rejected = (
                "C:/outside",
                r"C:\outside",
                r".\child",
                "../outside",
                "nested/file",
                r"nested\file",
                ".",
                "..",
                "NUL",
                "CON.txt",
                "name.",
                "name ",
                "stream:ads",
            )
            for name in rejected:
                with self.subTest(name=name):
                    with self.assertRaises(ValueError):
                        arb._admit_control_file(home, name, "control file")

    def test_actual_missing_create_round_trip_is_handle_bound(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "skills"
            home.mkdir()
            self.assertEqual(arb.load_name_file(home, ".blacklist.local"), set())
            self.assertFalse((home / ".blacklist.local").exists())
            arb.write_name_file(home, ".blacklist.local", {"beta", "alpha"}, False)
            self.assertEqual(
                (home / ".blacklist.local").read_bytes(),
                b"alpha\nbeta\n",
            )
            self.assertEqual(
                arb.load_name_file(home, ".blacklist.local"),
                {"alpha", "beta"},
            )

    def test_actual_leaf_symlink_write_is_rejected_without_outside_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            home = root / "skills"
            home.mkdir()
            outside = root / "outside.txt"
            outside.write_bytes(b"outside-secret\n")
            link = home / ".blacklist.local"
            try:
                link.symlink_to(outside)
            except OSError as error:
                self.skipTest(f"symlink fixture unavailable: {error}")
            with self.assertRaises(ValueError):
                arb.write_name_file(home, ".blacklist.local", {"attacker"}, False)
            self.assertEqual(outside.read_bytes(), b"outside-secret\n")

    def test_actual_root_symlink_read_is_rejected_without_outside_read(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            outside = root / "outside"
            outside.mkdir()
            (outside / ".blacklist.local").write_bytes(b"outside-secret\n")
            home = root / "skills"
            try:
                home.symlink_to(outside, target_is_directory=True)
            except OSError as error:
                self.skipTest(f"directory-symlink fixture unavailable: {error}")
            with self.assertRaises(ValueError):
                arb.load_name_file(home, ".blacklist.local")

    def _fake_mismatched_lease(self, outside: Path, message: str) -> object:
        descriptor = os.open(outside, os.O_RDWR)

        def reject_changed_identity() -> None:
            raise ValueError(message)

        return arb._ControlFileLease(descriptor, False, reject_changed_identity, lambda: None)

    def test_fake_leaf_swap_performs_zero_outside_reads(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            outside = Path(temporary) / "outside.txt"
            outside.write_bytes(b"outside-secret\n")
            lease = self._fake_mismatched_lease(outside, "control file leaf identity changed")
            with mock.patch.object(arb, "_open_verified_control_file", return_value=lease), mock.patch.object(
                arb.os, "read", side_effect=AssertionError("outside read attempted")
            ) as read_call:
                with self.assertRaisesRegex(ValueError, "leaf identity"):
                    arb.load_name_file(Path(temporary), ".blacklist.local")
            read_call.assert_not_called()
            self.assertEqual(outside.read_bytes(), b"outside-secret\n")

    def test_fake_root_swap_performs_zero_outside_writes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            outside = Path(temporary) / "outside.txt"
            outside.write_bytes(b"outside-secret\n")
            lease = self._fake_mismatched_lease(outside, "trusted skills root identity changed")
            with mock.patch.object(arb, "_open_verified_control_file", return_value=lease), mock.patch.object(
                arb.os, "lseek"
            ) as seek_call, mock.patch.object(arb.os, "ftruncate") as truncate_call, mock.patch.object(
                arb.os, "write"
            ) as write_call:
                with self.assertRaisesRegex(ValueError, "root identity"):
                    arb.write_name_file(Path(temporary), ".blacklist.local", {"attacker"}, False)
            seek_call.assert_not_called()
            truncate_call.assert_not_called()
            write_call.assert_not_called()
            self.assertEqual(outside.read_bytes(), b"outside-secret\n")

    @unittest.skipUnless(os.name == "nt", "Win32 ABI assertion")
    def test_windows_createfile_and_ntcreatefile_abis_are_pointer_sized(self) -> None:
        api = arb._windows_file_api()
        pointer_size = ctypes.sizeof(ctypes.c_void_p)
        self.assertEqual(ctypes.sizeof(api["HANDLE"]), pointer_size)
        self.assertIs(api["CreateFileW"].restype, api["HANDLE"])
        self.assertIs(api["NtCreateFile"].restype, api["NTSTATUS"])
        self.assertEqual(len(api["NtCreateFile"].argtypes), 11)
        self.assertIs(api["NtCreateFile"].argtypes[0]._type_, api["HANDLE"])
        self.assertEqual(ctypes.sizeof(api["UNICODE_STRING"]), 16 if pointer_size == 8 else 8)
        self.assertEqual(api["UNICODE_STRING"].Buffer.offset, 8 if pointer_size == 8 else 4)
        self.assertEqual(ctypes.sizeof(api["IO_STATUS_BLOCK"]), 16 if pointer_size == 8 else 8)
        self.assertEqual(api["IO_STATUS_BLOCK"].Information.offset, pointer_size)
        self.assertEqual(ctypes.sizeof(api["OBJECT_ATTRIBUTES"]), 48 if pointer_size == 8 else 24)
        self.assertEqual(api["OBJECT_ATTRIBUTES"].RootDirectory.offset, 8 if pointer_size == 8 else 4)
        self.assertEqual(api["OBJECT_ATTRIBUTES"].ObjectName.offset, 16 if pointer_size == 8 else 8)
        self.assertEqual(api["OBJECT_ATTRIBUTES"].Attributes.offset, 24 if pointer_size == 8 else 12)
        self.assertEqual(api["OBJECT_ATTRIBUTES"].SecurityDescriptor.offset, 32 if pointer_size == 8 else 16)
        self.assertEqual(api["OBJECT_ATTRIBUTES"].SecurityQualityOfService.offset, 40 if pointer_size == 8 else 20)
        self.assertEqual(ctypes.sizeof(api["FileDispositionInfo"]), 1)

    def test_windows_leaf_open_has_no_path_based_fallback(self) -> None:
        source = (ROOT / "scripts" / "arbitrate_skills_legacy.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        target = next(
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "_windows_open_verified_control_file"
        )
        calls = [
            child.func.id
            for child in ast.walk(target)
            if isinstance(child, ast.Call) and isinstance(child.func, ast.Name)
        ]
        self.assertNotIn("_windows_create_file", calls)
        self.assertNotIn("CreateFileW", calls)
        self.assertGreaterEqual(calls.count("_windows_nt_create_relative"), 2)
        target_source = ast.get_source_segment(source, target) or ""
        self.assertNotIn("control_path", target_source)
        self.assertIn("parent_handle = handles[-1]", target_source)
        relative_helper = next(
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "_windows_nt_create_relative"
        )
        helper_source = ast.get_source_segment(source, relative_helper) or ""
        self.assertIn("RootDirectory", helper_source)
        self.assertIn("_WINDOWS_OBJ_DONT_REPARSE", helper_source)
        self.assertIn('api["NtCreateFile"]', helper_source)
        self.assertNotIn("CreateFileW", helper_source)

    @unittest.skipUnless(os.name == "nt", "Win32 namespace-swap regression")
    def test_windows_injected_root_namespace_swap_is_rejected_before_open_or_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            home = root / "skills"
            moved = root / "skills-moved"
            outside = root / "outside"
            home.mkdir()
            outside.mkdir()
            directory_handle, error = arb._windows_create_file(
                home,
                access=0x0020 | 0x0080,
                share=0x1 | 0x2,
                disposition=3,
                flags=arb._WINDOWS_FILE_FLAG_BACKUP_SEMANTICS | arb._WINDOWS_FILE_FLAG_OPEN_REPARSE_POINT,
            )
            self.assertIsNotNone(directory_handle, error)
            assert directory_handle is not None
            directory_snapshot = arb._windows_handle_snapshot(directory_handle)
            swap_rejected: list[bool] = []

            def reject_swap_before_open(
                parent_handle: int, requested_name: str, **kwargs: int
            ) -> tuple[int | None, int, int, int]:
                try:
                    home.rename(moved)
                except PermissionError as error:
                    swap_rejected.append(True)
                    raise ValueError("injected root namespace swap rejected before mutation") from error
                raise AssertionError("pinned root namespace unexpectedly moved")

            with mock.patch.object(
                arb,
                "_windows_open_directory_chain",
                return_value=([directory_handle], (directory_snapshot,), (home,)),
            ), mock.patch.object(
                arb, "_windows_nt_create_relative", side_effect=reject_swap_before_open
            ), mock.patch.object(
                arb, "_windows_create_file", side_effect=AssertionError("absolute leaf open attempted")
            ) as absolute_open, mock.patch.object(
                arb.os, "lseek"
            ) as seek_call, mock.patch.object(
                arb.os, "ftruncate"
            ) as truncate_call, mock.patch.object(
                arb.os, "write"
            ) as write_call:
                with self.assertRaisesRegex(ValueError, "root namespace swap rejected before mutation"):
                    arb.write_name_file(home, ".blacklist.local", {"attacker"}, False)

            absolute_open.assert_not_called()
            seek_call.assert_not_called()
            truncate_call.assert_not_called()
            write_call.assert_not_called()
            self.assertEqual(swap_rejected, [True])
            self.assertFalse(moved.exists())
            self.assertFalse((home / ".blacklist.local").exists())
            self.assertFalse((outside / ".blacklist.local").exists())
            with self.assertRaises(OSError):
                arb._windows_handle_snapshot(directory_handle)

    @unittest.skipUnless(os.name == "nt", "Win32 forced namespace-move defense in depth")
    def test_windows_forced_root_namespace_move_stays_on_pinned_parent_and_cleans_transient_create(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            home = root / "skills"
            moved = root / "skills-pinned"
            outside = root / "outside"
            home.mkdir()
            outside.mkdir()
            outside_marker = outside / "marker.txt"
            outside_marker.write_bytes(b"outside-secret\n")
            directory_handle, error = arb._windows_create_file(
                home,
                access=0x0020 | 0x0080,
                # FILE_SHARE_DELETE is deliberately test-only: production omits
                # it, so the preceding test proves rejection before mutation.
                share=0x1 | 0x2 | 0x4,
                disposition=3,
                flags=arb._WINDOWS_FILE_FLAG_BACKUP_SEMANTICS | arb._WINDOWS_FILE_FLAG_OPEN_REPARSE_POINT,
            )
            self.assertIsNotNone(directory_handle, error)
            assert directory_handle is not None
            directory_snapshot = arb._windows_handle_snapshot(directory_handle)
            real_relative_open = arb._windows_nt_create_relative
            captured_leaf: list[int] = []
            captured_final_paths: list[str] = []

            def swap_then_open(parent_handle: int, requested_name: str, **kwargs: int) -> tuple[int | None, int, int, int]:
                home.rename(moved)
                try:
                    home.symlink_to(outside, target_is_directory=True)
                except OSError as error:
                    self.skipTest(f"directory-symlink fixture unavailable: {error}")
                result = real_relative_open(parent_handle, requested_name, **kwargs)
                if result[0] is not None:
                    captured_leaf.append(result[0])
                    captured_final_paths.append(arb._windows_handle_snapshot(result[0]).final_path)
                return result

            with mock.patch.object(
                arb,
                "_windows_open_directory_chain",
                return_value=([directory_handle], (directory_snapshot,), (home,)),
            ), mock.patch.object(
                arb, "_windows_nt_create_relative", side_effect=swap_then_open
            ), mock.patch.object(
                arb, "_windows_create_file", side_effect=AssertionError("absolute leaf open attempted")
            ) as absolute_open, mock.patch.object(
                arb.os, "lseek"
            ) as seek_call, mock.patch.object(
                arb.os, "ftruncate"
            ) as truncate_call, mock.patch.object(
                arb.os, "write"
            ) as write_call:
                with self.assertRaisesRegex(
                    ValueError,
                    "root/parent identity or final path changed|leaf reparse, hardlink, or final-path mismatch",
                ):
                    arb.write_name_file(home, ".blacklist.local", {"attacker"}, False)

            absolute_open.assert_not_called()
            seek_call.assert_not_called()
            truncate_call.assert_not_called()
            write_call.assert_not_called()
            self.assertEqual(outside_marker.read_bytes(), b"outside-secret\n")
            self.assertFalse((outside / ".blacklist.local").exists())
            self.assertFalse((moved / ".blacklist.local").exists())
            self.assertEqual(
                captured_final_paths,
                [arb._normalize_windows_final_path(str(moved / ".blacklist.local"))],
            )
            with self.assertRaises(OSError):
                arb._windows_handle_snapshot(directory_handle)
            self.assertEqual(len(captured_leaf), 1)
            with self.assertRaises(OSError):
                arb._windows_handle_snapshot(captured_leaf[0])

    @unittest.skipUnless(os.name == "nt", "Win32 namespace-swap regression")
    def test_windows_injected_parent_namespace_swap_has_zero_external_open_or_read_and_no_leak(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            parent = root / "trusted-parent"
            moved_parent = root / "trusted-parent-pinned"
            home = parent / "skills"
            outside = root / "outside"
            home.mkdir(parents=True)
            outside.mkdir()
            (home / ".blacklist.local").write_bytes(b"trusted\n")
            outside_control = outside / ".blacklist.local"
            outside_control.write_bytes(b"outside-secret\n")
            directory_handle, error = arb._windows_create_file(
                home,
                access=0x0020 | 0x0080,
                share=0x1 | 0x2,
                disposition=3,
                flags=arb._WINDOWS_FILE_FLAG_BACKUP_SEMANTICS | arb._WINDOWS_FILE_FLAG_OPEN_REPARSE_POINT,
            )
            self.assertIsNotNone(directory_handle, error)
            assert directory_handle is not None
            directory_snapshot = arb._windows_handle_snapshot(directory_handle)
            swap_rejected: list[bool] = []

            def swap_then_open(parent_handle: int, requested_name: str, **kwargs: int) -> tuple[int | None, int, int, int]:
                try:
                    parent.rename(moved_parent)
                except PermissionError as error:
                    swap_rejected.append(True)
                    raise ValueError("injected parent namespace swap rejected before mutation") from error
                raise AssertionError("pinned parent namespace unexpectedly moved")

            with mock.patch.object(
                arb,
                "_windows_open_directory_chain",
                return_value=([directory_handle], (directory_snapshot,), (home,)),
            ), mock.patch.object(
                arb, "_windows_nt_create_relative", side_effect=swap_then_open
            ), mock.patch.object(
                arb, "_windows_create_file", side_effect=AssertionError("absolute leaf open attempted")
            ) as absolute_open, mock.patch.object(
                arb.os, "read", side_effect=AssertionError("external read attempted")
            ) as read_call:
                with self.assertRaisesRegex(ValueError, "parent namespace swap rejected before mutation"):
                    arb.load_name_file(home, ".blacklist.local")

            absolute_open.assert_not_called()
            read_call.assert_not_called()
            self.assertEqual(swap_rejected, [True])
            self.assertEqual(outside_control.read_bytes(), b"outside-secret\n")
            self.assertFalse(moved_parent.exists())
            self.assertEqual((home / ".blacklist.local").read_bytes(), b"trusted\n")
            with self.assertRaises(OSError):
                arb._windows_handle_snapshot(directory_handle)

    @unittest.skipUnless(os.name == "nt", "Win32 preflight-to-handle identity regression")
    def test_windows_ordinary_root_swap_after_preflight_is_rejected_before_leaf_open(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            home = root / "skills"
            original = root / "skills-original"
            home.mkdir()
            real_admit = arb._admit_control_file
            before_handles = arb._windows_process_handle_count()

            def admit_then_swap(skills_home: Path, requested_name: str, label: str) -> Path:
                result = real_admit(skills_home, requested_name, label)
                home.rename(original)
                home.mkdir()
                (home / requested_name).write_bytes(b"replacement-root-data\n")
                return result

            with mock.patch.object(
                arb, "_admit_control_file", side_effect=admit_then_swap
            ), mock.patch.object(
                arb, "_windows_nt_create_relative", side_effect=AssertionError("leaf open after root swap")
            ) as relative_open, mock.patch.object(
                arb.os, "read", side_effect=AssertionError("replacement-root read attempted")
            ) as read_call:
                with self.assertRaisesRegex(ValueError, "root changed after control-file preflight"):
                    arb.load_name_file(home, ".blacklist.local")

            relative_open.assert_not_called()
            read_call.assert_not_called()
            self.assertEqual((home / ".blacklist.local").read_bytes(), b"replacement-root-data\n")
            self.assertFalse((original / ".blacklist.local").exists())
            self.assertEqual(arb._windows_process_handle_count(), before_handles)

    @unittest.skipUnless(os.name == "nt", "Win32 full-chain handle cleanup regression")
    def test_windows_rejected_create_closes_every_chain_and_leaf_handle(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "skills"
            home.mkdir()
            real_chain = arb._windows_open_directory_chain
            real_relative = arb._windows_nt_create_relative
            captured_roots: list[int] = []
            captured_leaf: list[int] = []
            before_handles = arb._windows_process_handle_count()

            def capture_chain(*args: object, **kwargs: object) -> object:
                result = real_chain(*args, **kwargs)
                captured_roots.extend(result[0])
                return result

            def corrupt_create_information(*args: object, **kwargs: object) -> tuple[int | None, int, int, int]:
                result = real_relative(*args, **kwargs)
                if result[0] is not None:
                    captured_leaf.append(result[0])
                return result[0], result[1], result[2], 999

            with mock.patch.object(
                arb, "_windows_open_directory_chain", side_effect=capture_chain
            ), mock.patch.object(
                arb, "_windows_nt_create_relative", side_effect=corrupt_create_information
            ):
                with self.assertRaisesRegex(ValueError, "unexpected disposition"):
                    arb.write_name_file(home, ".blacklist.local", {"attacker"}, False)

            self.assertTrue(captured_roots)
            self.assertEqual(len(captured_leaf), 1)
            for handle in [*captured_roots, *captured_leaf]:
                with self.assertRaises(OSError):
                    arb._windows_handle_snapshot(handle)
            self.assertFalse((home / ".blacklist.local").exists())
            self.assertEqual(arb._windows_process_handle_count(), before_handles)

    @unittest.skipUnless(os.name == "nt", "Win32 delete-mark failure cleanup regression")
    def test_windows_delete_mark_failure_still_runs_every_handle_close(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "skills"
            home.mkdir()
            real_chain = arb._windows_open_directory_chain
            real_relative = arb._windows_nt_create_relative
            captured_roots: list[int] = []
            captured_leaf: list[int] = []
            before_handles = arb._windows_process_handle_count()

            def capture_chain(*args: object, **kwargs: object) -> object:
                result = real_chain(*args, **kwargs)
                captured_roots.extend(result[0])
                return result

            def corrupt_create_information(*args: object, **kwargs: object) -> tuple[int | None, int, int, int]:
                result = real_relative(*args, **kwargs)
                if result[0] is not None:
                    captured_leaf.append(result[0])
                return result[0], result[1], result[2], 999

            with mock.patch.object(
                arb, "_windows_open_directory_chain", side_effect=capture_chain
            ), mock.patch.object(
                arb, "_windows_nt_create_relative", side_effect=corrupt_create_information
            ), mock.patch.object(
                arb, "_windows_mark_delete_on_close", side_effect=OSError("injected delete-mark failure")
            ):
                with self.assertRaisesRegex(RuntimeError, "all closure paths ran"):
                    arb.write_name_file(home, ".blacklist.local", {"attacker"}, False)

            self.assertTrue(captured_roots)
            self.assertEqual(len(captured_leaf), 1)
            for handle in [*captured_roots, *captured_leaf]:
                with self.assertRaises(OSError):
                    arb._windows_handle_snapshot(handle)
            self.assertEqual((home / ".blacklist.local").read_bytes(), b"")
            self.assertEqual(arb._windows_process_handle_count(), before_handles)
            (home / ".blacklist.local").unlink()

    @unittest.skipUnless(os.name == "nt", "Win32 CRT handle transfer failure regression")
    def test_windows_open_osfhandle_failure_closes_raw_leaf_and_full_chain(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "skills"
            home.mkdir()
            control = home / ".blacklist.local"
            control.write_bytes(b"safe\n")
            real_chain = arb._windows_open_directory_chain
            real_relative = arb._windows_nt_create_relative
            captured_roots: list[int] = []
            captured_leaf: list[int] = []
            before_handles = arb._windows_process_handle_count()

            def capture_chain(*args: object, **kwargs: object) -> object:
                result = real_chain(*args, **kwargs)
                captured_roots.extend(result[0])
                return result

            def capture_relative(*args: object, **kwargs: object) -> tuple[int | None, int, int, int]:
                result = real_relative(*args, **kwargs)
                if result[0] is not None:
                    captured_leaf.append(result[0])
                return result

            with mock.patch.object(
                arb, "_windows_open_directory_chain", side_effect=capture_chain
            ), mock.patch.object(
                arb, "_windows_nt_create_relative", side_effect=capture_relative
            ), mock.patch(
                "msvcrt.open_osfhandle", side_effect=OSError("injected CRT descriptor transfer failure")
            ):
                with self.assertRaisesRegex(OSError, "CRT descriptor transfer failure"):
                    arb.load_name_file(home, ".blacklist.local")

            self.assertTrue(captured_roots)
            self.assertEqual(len(captured_leaf), 1)
            for handle in [*captured_roots, *captured_leaf]:
                with self.assertRaises(OSError):
                    arb._windows_handle_snapshot(handle)
            self.assertEqual(control.read_bytes(), b"safe\n")
            self.assertEqual(arb._windows_process_handle_count(), before_handles)

    @unittest.skipUnless(os.name == "nt", "Win32 handle ownership regression")
    def test_windows_success_round_trips_do_not_leak_process_handles(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "skills"
            home.mkdir()
            before_handles = arb._windows_process_handle_count()
            for index in range(20):
                arb.write_name_file(home, ".blacklist.local", {f"name-{index}"}, False)
                self.assertEqual(arb.load_name_file(home, ".blacklist.local"), {f"name-{index}"})
            self.assertEqual(arb._windows_process_handle_count(), before_handles)

    @unittest.skipUnless(os.name == "nt", "Win32 failed NtCreateFile handle regression")
    def test_windows_ntcreate_failure_defensively_closes_returned_handle(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            leaf = Path(temporary) / "leaf.txt"
            leaf.write_bytes(b"safe\n")
            raw_handle, error = arb._windows_create_file(
                leaf,
                access=0x0080,
                share=0x1 | 0x2,
                disposition=3,
                flags=arb._WINDOWS_FILE_FLAG_OPEN_REPARSE_POINT,
            )
            self.assertIsNotNone(raw_handle, error)
            assert raw_handle is not None
            real_api = dict(arb._windows_file_api())

            def failed_ntcreate(handle_out: object, *_args: object) -> int:
                ctypes.cast(handle_out, ctypes.POINTER(real_api["HANDLE"])).contents.value = raw_handle
                return ctypes.c_int32(0xC0000022).value

            fake_api = dict(real_api)
            fake_api["NtCreateFile"] = failed_ntcreate
            fake_api["RtlNtStatusToDosError"] = lambda _status: 5
            with mock.patch.object(arb, "_windows_file_api", return_value=fake_api):
                result = arb._windows_nt_create_relative(
                    1,
                    ".blacklist.local",
                    access=0x0080 | 0x00100000,
                    disposition=arb._WINDOWS_FILE_OPEN,
                    share=0x1 | 0x2,
                )
            self.assertEqual(result[0], None)
            self.assertEqual(result[1], 5)
            with self.assertRaises(OSError):
                arb._windows_handle_snapshot(raw_handle)

    def test_control_payload_functions_do_not_use_path_text_io(self) -> None:
        tree = ast.parse((ROOT / "scripts" / "arbitrate_skills_legacy.py").read_text(encoding="utf-8"))
        guarded = {"load_name_file", "write_name_file"}
        forbidden: list[tuple[str, str]] = []
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in guarded:
                for child in ast.walk(node):
                    if isinstance(child, ast.Attribute) and child.attr in {"read_text", "write_text", "read_bytes", "write_bytes"}:
                        forbidden.append((node.name, child.attr))
        self.assertEqual(forbidden, [])

    def test_isolated_main_dry_run_uses_filename_controls_and_makes_no_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            home = root / "skills"
            source = root / "source"
            home.mkdir()
            (source / "alpha").mkdir(parents=True)
            (source / "alpha" / "SKILL.md").write_text("safe\n", encoding="utf-8")
            before = sorted(path.relative_to(home).as_posix() for path in home.rglob("*"))
            argv = [
                "arbitrate_skills.py",
                "alpha",
                "--dest",
                str(home),
                "--source-dir",
                str(source),
                "--dry-run",
                "--blacklist",
                ".blacklist.local",
                "--whitelist",
                ".whitelist.local",
                "--immutable",
                ".immutable.local",
                "--window",
                "1",
                "--baseline-window",
                "1",
                "--preserve-existing-rg",
            ]
            stdout, stderr = io.StringIO(), io.StringIO()
            with mock.patch.object(sys, "argv", argv), mock.patch.object(
                arb, "sample_counter", return_value=[0]
            ), contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                self.assertEqual(arb.main(), 0, stderr.getvalue())
            self.assertIn("alpha", stdout.getvalue())
            self.assertEqual(
                before,
                sorted(path.relative_to(home).as_posix() for path in home.rglob("*")),
            )


if __name__ == "__main__":
    unittest.main()
